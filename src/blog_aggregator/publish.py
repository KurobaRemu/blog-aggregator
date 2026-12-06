"""定时发布流水线：同步 data/site 分支、增量抓取并发布静态站点。"""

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
    """publish 管理的分支 worktree；data 与 site 共用同一结构。"""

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
    site_branch: str | None = None
    site_commit: str | None = None
    site_branch_created: bool = False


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


def _prepare_branch_worktree(
    repo: str | Path,
    workdir: str | Path,
    *,
    remote: str,
    branch: str,
    create_if_missing: bool,
    purpose: str,
    missing_hint: str,
) -> DataBranch:
    """把指定分支检出到独立 worktree，供 data/site 发布共用。"""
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
        raise PublishError(f"{purpose} worktree 不能与主仓库工作树相同")
    if worktree.exists():
        if worktree not in _worktree_paths(repo_path):
            raise PublishError(
                f"{worktree} 已存在且不是 {repo_path} 的 worktree，拒绝覆盖"
            )
        if not (worktree / WORKTREE_MARKER).is_file():
            raise PublishError(
                f"{worktree} 不是 publish 创建的 {purpose} worktree"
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
                f"远端 {remote}/{branch} 分支不存在，{missing_hint}"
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
    return _prepare_branch_worktree(
        repo,
        workdir,
        remote=remote,
        branch=branch,
        create_if_missing=create_if_missing,
        purpose="data",
        missing_hint="请先运行 publish 创建 data 分支",
    )


def _prepare_site_branch(
    repo: str | Path,
    workdir: str | Path,
    *,
    remote: str,
    branch: str,
) -> DataBranch:
    return _prepare_branch_worktree(
        repo,
        workdir,
        remote=remote,
        branch=branch,
        create_if_missing=True,
        purpose="site",
        missing_hint="",
    )


def _push_with_retry(
    checkout: DataBranch,
    *,
    attempts: int = 3,
    label: str | None = None,
) -> str:
    branch_label = label or f"{checkout.branch} 分支"
    remote_ref = f"refs/remotes/{checkout.remote}/{checkout.branch}"
    last_error = ""
    for attempt in range(1, attempts + 1):
        push = _git(
            ["push", checkout.remote, f"HEAD:{checkout.branch}"],
            cwd=checkout.path,
            check=False,
        )
        if push.returncode == 0:
            return _git(
                ["rev-parse", "HEAD"], cwd=checkout.path
            ).stdout.strip()

        last_error = (push.stderr or push.stdout).strip()
        if attempt == attempts:
            break
        fetch = _git(
            [
                "fetch",
                "--no-tags",
                checkout.remote,
                f"+refs/heads/{checkout.branch}:{remote_ref}",
            ],
            cwd=checkout.path,
            check=False,
        )
        if fetch.returncode != 0:
            continue
        rebase = _git(["rebase", remote_ref], cwd=checkout.path, check=False)
        if rebase.returncode != 0:
            _git(["rebase", "--abort"], cwd=checkout.path, check=False)
            detail = (rebase.stderr or rebase.stdout).strip()
            raise PublishError(
                f"{branch_label}推送被拒，且无法 rebase 到远端: {detail}"
            )
    raise PublishError(f"推送 {branch_label}失败: {last_error}")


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


def _clear_site_worktree(worktree: Path) -> None:
    """清空静态站点文件，但保留 worktree 元数据与 publish 标记。"""
    for child in worktree.iterdir():
        if child.name in {".git", WORKTREE_MARKER}:
            continue
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()


def _mirror_site_output(site: DataBranch, out_dir: str | Path) -> None:
    """把构建产物完整镜像到 site worktree。"""
    out = Path(out_dir).expanduser()
    if not out.is_dir():
        raise PublishError(f"静态站点输出目录不存在: {out}")
    out_path = out.resolve()
    site_path = site.path.resolve()
    if (
        out_path == site_path
        or site_path in out_path.parents
        or out_path in site_path.parents
    ):
        raise PublishError("静态站点输出目录与 site worktree 不能互相包含")

    _clear_site_worktree(site.path)
    for child in out.iterdir():
        if child.name in {".git", WORKTREE_MARKER}:
            continue
        target = site.path / child.name
        if child.is_dir() and not child.is_symlink():
            shutil.copytree(child, target, symlinks=True)
        else:
            shutil.copy2(child, target, follow_symlinks=False)
    (site.path / ".nojekyll").touch()


def _sync_site_branch(
    site: DataBranch,
    out_dir: str | Path,
    *,
    message: str,
) -> str | None:
    """镜像站点、提交并推送；静态产物无变化时返回 None。"""
    _mirror_site_output(site, out_dir)
    _git(["add", "-A", "--", "."], cwd=site.path)
    # add -A 会看到 worktree 标记；立即移出 index，保证永不进入提交。
    _git(
        ["rm", "--cached", "--ignore-unmatch", "--", WORKTREE_MARKER],
        cwd=site.path,
        check=False,
    )
    changed = _git(["diff", "--cached", "--quiet"], cwd=site.path, check=False)
    if changed.returncode == 0:
        return None
    if changed.returncode != 1:
        detail = (changed.stderr or changed.stdout).strip()
        raise PublishError(f"检查 site 分支变更失败: {detail}")
    _git(["commit", "-m", message], cwd=site.path)
    return _push_with_retry(site, label="site 分支")


def render_summary(
    *,
    collect: CollectReport,
    data: DataBranch,
    data_commit: str | None,
    build: BuildResult,
    site_branch: str | None = None,
    site_commit: str | None = None,
    site_branch_created: bool = False,
) -> str:
    ok_count = len(collect.results) - len(collect.failures)
    if data_commit is None:
        branch_state = f"`{DB_NAME}` 无变化"
    else:
        action = "新建并推送" if data.created else "更新并推送"
        branch_state = f"{action} `{data_commit[:7]}`"

    if site_branch is None:
        site_state = "未启用（仅本地构建）"
    elif site_commit is None:
        site_state = f"`{site_branch}` 无变化"
    else:
        action = "新建并推送" if site_branch_created else "更新并推送"
        site_state = f"{action} `{site_commit[:7]}`"

    lines = [
        "## blog-aggregator 发布",
        "",
        "| 指标 | 值 |",
        "| --- | --- |",
        f"| 源 | {len(collect.results)}（成功 {ok_count} / 失败 {len(collect.failures)}） |",
        f"| 条目 | 抓取 {collect.fetched_count} / 新增 {collect.added_count} |",
        f"| data 分支 | `{data.branch}` {branch_state} |",
        f"| site 分支 | {site_state} |",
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
    site_dir: str | Path | None = None,
    site_branch: str = "site",
    now: str | None = None,
    max_workers: int = 16,
    fetcher: Callable[[Source], list[Entry]] | None = None,
) -> PublishResult:
    """同步 data 分支、collect、提交推送并构建站点。

    单源抓取失败只会写进汇总，不中断发布；只有 git、参数或构建错误
    才会抛出 PublishError，对应 collect CLI 的退出码 >= 2。传入
    `site_dir` 时再把构建产物镜像并推送到 `site_branch`。
    """
    data = prepare_data_branch(
        repo, data_dir, remote=remote, branch=branch
    )
    if site_dir is not None:
        site_path = Path(site_dir).expanduser()
        if not site_path.is_absolute():
            site_path = Path.cwd() / site_path
        if site_path.resolve() == data.path:
            raise PublishError("site worktree 不能与 data worktree 相同")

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

    site_commit: str | None = None
    site_branch_created = False
    result_site_branch: str | None = None
    if site_dir is not None:
        site = _prepare_site_branch(
            repo,
            site_dir,
            remote=remote,
            branch=site_branch,
        )
        site_commit = _sync_site_branch(
            site,
            build.out_dir,
            message=f"site: {fetched_at} 构建静态站点",
        )
        site_branch_created = site.created
        result_site_branch = site.branch

    summary = render_summary(
        collect=report,
        data=data,
        data_commit=data_commit,
        build=build,
        site_branch=result_site_branch,
        site_commit=site_commit,
        site_branch_created=site_branch_created,
    )
    _write_summary(summary_path, summary)
    return PublishResult(
        collect=report,
        collect_exit_code=1 if report.failures else 0,
        data_branch=data,
        data_commit=data_commit,
        build=build,
        summary=summary,
        site_branch=result_site_branch,
        site_commit=site_commit,
        site_branch_created=site_branch_created,
    )
