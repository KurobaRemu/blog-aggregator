"""定时发布流水线：同步 data 分支、增量抓取、提交推送并构建站点。"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from blog_aggregator.catalog import Source
from blog_aggregator.collect import CollectReport, run_collect
from blog_aggregator.models import Entry
from blog_aggregator.site import BuildResult, build_site
from blog_aggregator.store import utc_now_iso

DEFAULT_REMOTE = "origin"
DEFAULT_BRANCH = "data"
DB_NAME = "entries.db"
VERDICTS_NAME = "verdicts.jsonl"
IDENTITY_NAME = "github-actions[bot]"
IDENTITY_EMAIL = "41898282+github-actions[bot]@users.noreply.github.com"
WORKTREE_MARKER = ".blog-aggregator-data-worktree"


class PublishError(RuntimeError):
    """同步、提交或推送 data 分支失败。"""


@dataclass(frozen=True)
class DataBranch:
    path: Path
    branch: str
    remote: str
    created: bool


@dataclass(frozen=True)
class PublishResult:
    collect: CollectReport
    collect_exit_code: int
    data_branch: DataBranch
    data_commit: str | None
    build: BuildResult
    summary: str


def _git(
    args: Sequence[str],
    *,
    cwd: Path,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise PublishError(
            f"git {' '.join(args)} 失败（退出码 {result.returncode}）: {detail}"
        )
    return result


def _worktree_paths(repo: Path) -> set[Path]:
    listing = _git(["worktree", "list", "--porcelain"], cwd=repo).stdout
    paths: set[Path] = set()
    for line in listing.splitlines():
        if line.startswith("worktree "):
            paths.add(Path(line.removeprefix("worktree ")).resolve())
    return paths


def _ensure_identity(worktree: Path) -> None:
    for key, value in (
        ("user.name", IDENTITY_NAME),
        ("user.email", IDENTITY_EMAIL),
    ):
        current = _git(["config", "--get", key], cwd=worktree, check=False)
        if current.returncode != 0 or not current.stdout.strip():
            _git(["config", key, value], cwd=worktree)


def prepare_data_branch(
    repo: str | Path,
    workdir: str | Path,
    *,
    remote: str = DEFAULT_REMOTE,
    branch: str = DEFAULT_BRANCH,
    create_if_missing: bool = True,
) -> DataBranch:
    """把 data 分支检出到独立 worktree。

    默认在远端分支不存在时创建孤儿分支；judge 等只写任务传
    `create_if_missing=False`，避免误建没有 `entries.db` 的空分支。
    """
    repo_path = Path(repo).expanduser().resolve()
    worktree = Path(workdir).expanduser()
    if not worktree.is_absolute():
        worktree = Path.cwd() / worktree
    worktree = worktree.resolve()

    inside = _git(
        ["rev-parse", "--is-inside-work-tree"], cwd=repo_path, check=False
    )
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        raise PublishError(f"{repo_path} 不是 git 工作树")

    if worktree == repo_path:
        raise PublishError("data worktree 不能与主仓库工作树相同")
    if worktree.exists():
        if worktree not in _worktree_paths(repo_path):
            raise PublishError(
                f"{worktree} 已存在且不是 {repo_path} 的 worktree，拒绝覆盖"
            )
        if not (worktree / WORKTREE_MARKER).is_file():
            raise PublishError(
                f"{worktree} 不是 publish 创建的 worktree"
                f"（缺少 {WORKTREE_MARKER}），拒绝覆盖"
            )
        _git(
            ["worktree", "remove", "--force", str(worktree)],
            cwd=repo_path,
            check=False,
        )
        if worktree.exists():
            shutil.rmtree(worktree)
    _git(["worktree", "prune"], cwd=repo_path, check=False)

    remote_ref = f"refs/remotes/{remote}/{branch}"
    probe = _git(
        [
            "ls-remote",
            "--exit-code",
            "--heads",
            remote,
            f"refs/heads/{branch}",
        ],
        cwd=repo_path,
        check=False,
    )
    if probe.returncode == 0 and probe.stdout.strip():
        _git(
            [
                "fetch",
                "--no-tags",
                remote,
                f"+refs/heads/{branch}:{remote_ref}",
            ],
            cwd=repo_path,
        )
        _git(
            ["worktree", "add", "--detach", str(worktree), remote_ref],
            cwd=repo_path,
        )
        created = False
    else:
        if not create_if_missing:
            raise PublishError(
                f"远端 {remote}/{branch} 分支不存在，"
                "请先运行 publish 创建 data 分支"
            )
        local_branch = _git(
            ["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"],
            cwd=repo_path,
            check=False,
        )
        if local_branch.returncode == 0:
            _git(
                ["worktree", "add", "--detach", str(worktree), f"refs/heads/{branch}"],
                cwd=repo_path,
            )
            created = False
        else:
            _git(
                [
                    "worktree",
                    "add",
                    "--orphan",
                    "-b",
                    branch,
                    str(worktree),
                ],
                cwd=repo_path,
            )
            created = True

    _ensure_identity(worktree)
    (worktree / WORKTREE_MARKER).write_text(
        "managed by blog-aggregate publish\n", encoding="utf-8"
    )
    return DataBranch(
        path=worktree,
        branch=branch,
        remote=remote,
        created=created,
    )


def _push_with_retry(data: DataBranch, *, attempts: int = 3) -> str:
    remote_ref = f"refs/remotes/{data.remote}/{data.branch}"
    last_error = ""
    for attempt in range(1, attempts + 1):
        push = _git(
            ["push", data.remote, f"HEAD:{data.branch}"],
            cwd=data.path,
            check=False,
        )
        if push.returncode == 0:
            return _git(["rev-parse", "HEAD"], cwd=data.path).stdout.strip()

        last_error = (push.stderr or push.stdout).strip()
        if attempt == attempts:
            break
        fetch = _git(
            [
                "fetch",
                "--no-tags",
                data.remote,
                f"+refs/heads/{data.branch}:{remote_ref}",
            ],
            cwd=data.path,
            check=False,
        )
        if fetch.returncode != 0:
            continue
        rebase = _git(["rebase", remote_ref], cwd=data.path, check=False)
        if rebase.returncode != 0:
            _git(["rebase", "--abort"], cwd=data.path, check=False)
            detail = (rebase.stderr or rebase.stdout).strip()
            raise PublishError(
                f"data 分支推送被拒，且无法 rebase 到远端: {detail}"
            )
    raise PublishError(f"推送 data 分支失败: {last_error}")


def commit_paths(
    data: DataBranch,
    paths: Sequence[str | Path],
    *,
    message: str,
    push: bool = True,
) -> str | None:
    """只提交指定路径；没有变化时返回 None。

    `push=False` 时只创建本地提交，供需要分阶段处理的调用方使用。
    """
    relative_paths = [str(path) for path in paths]
    if not relative_paths:
        return None
    _git(["add", "--", *relative_paths], cwd=data.path)
    status = _git(
        ["status", "--porcelain", "--", *relative_paths], cwd=data.path
    )
    if not status.stdout.strip():
        return None
    _git(["commit", "-m", message, "--", *relative_paths], cwd=data.path)
    if not push:
        return _git(["rev-parse", "HEAD"], cwd=data.path).stdout.strip()
    return _push_with_retry(data)


def commit_data_branch(data: DataBranch, *, message: str) -> str | None:
    """只提交 entries.db；没有变化时返回 None。"""
    return commit_paths(data, (DB_NAME,), message=message)


def render_summary(
    *,
    collect: CollectReport,
    data: DataBranch,
    data_commit: str | None,
    build: BuildResult,
) -> str:
    ok_count = len(collect.results) - len(collect.failures)
    if data_commit is None:
        branch_state = f"`{DB_NAME}` 无变化"
    else:
        action = "新建并推送" if data.created else "更新并推送"
        branch_state = f"{action} `{data_commit[:7]}`"

    lines = [
        "## blog-aggregator 发布",
        "",
        "| 指标 | 值 |",
        "| --- | --- |",
        f"| 源 | {len(collect.results)}（成功 {ok_count} / 失败 {len(collect.failures)}） |",
        f"| 条目 | 抓取 {collect.fetched_count} / 新增 {collect.added_count} |",
        f"| data 分支 | `{data.branch}` {branch_state} |",
        f"| 站点 | 首页 {build.home_entries} 条 / 源页 {build.source_pages} 个 |",
        "",
        "### 失败源",
    ]
    if collect.failures:
        lines.extend(
            f"- 源失败: {result.source.name}: {result.run.error}"
            for result in collect.failures
        )
        lines.extend(("", "单源失败不影响 data 分支提交与站点发布。"))
    else:
        lines.append("无")
    return "\n".join(lines) + "\n"


def _write_summary(path: str | Path | None, markdown: str) -> None:
    if path is None:
        return
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(markdown)


def run_publish(
    *,
    repo: str | Path,
    data_dir: str | Path,
    out_dir: str | Path,
    sources: Sequence[Source],
    summary_path: str | Path | None = None,
    remote: str = DEFAULT_REMOTE,
    branch: str = DEFAULT_BRANCH,
    now: str | None = None,
    max_workers: int = 16,
    fetcher: Callable[[Source], list[Entry]] | None = None,
) -> PublishResult:
    """同步 data 分支、collect、提交推送，再构建静态站点。

    单源抓取失败只会写进汇总，不中断发布；只有 git、参数或构建错误
    才会抛出 PublishError，对应 collect CLI 的退出码 >= 2。
    """
    data = prepare_data_branch(
        repo, data_dir, remote=remote, branch=branch
    )
    db_path = data.path / DB_NAME
    try:
        report = run_collect(
            db_path,
            sources=sources,
            fetcher=fetcher,
            now=now,
            max_workers=max_workers,
        )
    except ValueError as exc:
        raise PublishError(f"抓取参数无效: {exc}") from exc

    fetched_at = (
        report.runs[0].fetched_at if report.runs else utc_now_iso()
    )
    message = (
        f"data: {fetched_at} 抓取，新增 {report.added_count} 条，"
        f"失败 {len(report.failures)} 源"
    )
    data_commit = commit_data_branch(data, message=message)

    verdicts_path = data.path / VERDICTS_NAME
    build = build_site(
        db_path,
        out_dir,
        verdicts_path=verdicts_path if verdicts_path.is_file() else None,
        sources=sources,
    )
    summary = render_summary(
        collect=report,
        data=data,
        data_commit=data_commit,
        build=build,
    )
    _write_summary(summary_path, summary)
    return PublishResult(
        collect=report,
        collect_exit_code=1 if report.failures else 0,
        data_branch=data,
        data_commit=data_commit,
        build=build,
        summary=summary,
    )
