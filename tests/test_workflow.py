import json
import re
import sqlite3
import subprocess
from pathlib import Path

import httpx
import pytest

from blog_aggregator.catalog import load_sources
from blog_aggregator.judge import (
    ArticleContent,
    JudgeCredentialError,
    MagpieClient,
)
from blog_aggregator.models import Entry
from blog_aggregator.publish import PublishError, commit_data_branch, run_publish

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "publish.yml"


def git(
    args: list[str], cwd: Path, *, check: bool = True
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
        raise AssertionError(
            f"git {' '.join(args)} 失败: "
            f"{result.stderr or result.stdout}"
        )
    return result


def make_entry(title: str, url: str, source: str) -> Entry:
    return Entry(
        title=title,
        url=url,
        published_at="2026-12-01T00:00:00Z",
        source=source,
    )


ALPHA_ONE = make_entry(
    "Alpha One", "https://alpha.example/one", "Alpha Engineering"
)
ALPHA_TWO = make_entry(
    "Alpha Two", "https://alpha.example/two", "Alpha Engineering"
)
BETA_ONE = make_entry(
    "Beta One", "https://beta.example/one", "Beta Engineering"
)


def fetcher_for(
    entries: dict[str, list[Entry]],
    *,
    failures: dict[str, str] | None = None,
):
    failures = failures or {}

    def fetch(source) -> list[Entry]:
        if source.id in failures:
            raise RuntimeError(failures[source.id])
        return list(entries.get(source.id, []))

    return fetch


@pytest.fixture
def remote_repo(tmp_path: Path) -> dict[str, Path]:
    bare = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    git(["init", "--bare", str(bare)], cwd=tmp_path)
    git(["init", "-b", "main", str(repo)], cwd=tmp_path)
    git(["config", "user.name", "test"], cwd=repo)
    git(["config", "user.email", "test@example.com"], cwd=repo)
    if (Path("/dev/null")).exists():
        git(["config", "core.hooksPath", "/dev/null"], cwd=repo)

    (repo / "sources.toml").write_text(
        """
[[sources]]
id = "alpha"
name = "Alpha Engineering"
kind = "feed"
url = "https://alpha.example/feed"
judge_backfill = true

[[sources]]
id = "beta"
name = "Beta Engineering"
kind = "feed"
url = "https://beta.example/feed"
judge_backfill = true
""".lstrip(),
        encoding="utf-8",
    )
    (repo / "README.md").write_text("test repo\n", encoding="utf-8")
    git(["add", "."], cwd=repo)
    git(["commit", "-m", "initial"], cwd=repo)
    git(["remote", "add", "origin", str(bare)], cwd=repo)
    git(["push", "origin", "main"], cwd=repo)
    return {"bare": bare, "repo": repo}


def clone_branch(bare: Path, branch: str, dest: Path) -> Path:
    git(
        [
            "clone",
            "--quiet",
            "--branch",
            branch,
            "--single-branch",
            str(bare),
            str(dest),
        ],
        cwd=dest.parent,
    )
    return dest


def clone_data(bare: Path, dest: Path) -> Path:
    return clone_branch(bare, "data", dest)


def entries_by_url(db_path: Path) -> dict[str, tuple[str, int]]:
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute(
            "SELECT url, title, backfill FROM entries"
        ).fetchall()
    return {url: (title, backfill) for url, title, backfill in rows}


def test_publish_workflow_contract() -> None:
    text = WORKFLOW_PATH.read_text(encoding="utf-8")

    assert "schedule:" in text
    assert re.search(r"cron:\s*'0 2,14 \* \* \*'", text)
    assert "workflow_dispatch:" in text
    assert "concurrency:" in text
    assert "group: blog-aggregator-publish" in text
    assert "cancel-in-progress: false" in text
    assert "cancel-in-progress: true" not in text

    assert "permissions:\n  contents: write" in text
    assert "pages: write" not in text
    assert "id-token: write" not in text

    assert "actions/checkout@v4" in text
    assert "ref: main" in text
    assert "actions/setup-python@v5" in text
    assert "python-version: '3.12'" in text
    assert "pip install ." in text
    assert "pnpm/action-setup@v4" in text
    assert "version: 10.33.4" in text
    assert "actions/setup-node@v4" in text
    assert "node-version: '22'" in text
    assert "cache: pnpm" in text
    assert "cache-dependency-path: web/pnpm-lock.yaml" in text
    assert "pnpm --dir web install --frozen-lockfile" in text
    assert "SITE_RENDERER" not in text
    assert "SITE_WEB_DIR: ${{ github.workspace }}/web" in text
    assert "blog-aggregate publish" in text
    assert "--sources sources.toml" in text
    assert "--out _site" in text
    assert "--site-dir site-branch" in text
    assert "--site-branch site" in text
    assert "GITHUB_STEP_SUMMARY" in text
    assert "actions/upload-pages-artifact" not in text
    assert "actions/deploy-pages" not in text
    assert "name: github-pages" not in text

    # 单源失败等价 collect exit 1，必须继续提交/构建；workflow 由
    # publish 统一处理，而不是直接调用会在失败时返回 1 的 collect。
    assert "单源失败" in text
    assert "exit 1" in text
    assert "blog-aggregate collect" not in text
    assert text.count("jobs:") == 1
    assert text.count("group: blog-aggregator-publish") == 1
    assert "name: Collect, judge, commit data and site branches" in text
    assert "--judge" in text
    assert "JUDGE_API_KEY: ${{ secrets.JUDGE_API_KEY }}" in text
    assert "JUDGE_BASE_URL: https://api.deepseek.com" in text
    assert "JUDGE_MODEL: deepseek-flash" in text
    assert 'JUDGE_DISABLE_THINKING: "1"' in text
    assert 'JUDGE_MAX_TOKENS: "512"' in text
    assert 'JUDGE_CONCURRENCY: "8"' in text
    assert "--judge-limit" in text
    assert "--judge-max-minutes" in text
    assert "judge_limit" in text
    assert "|| '400'" in text
    assert "|| '15'" in text
    assert "不让本步骤失败" in text


def test_judge_drain_workflow_reuses_publish_lock() -> None:
    text = (REPO_ROOT / ".github" / "workflows" / "judge-drain.yml").read_text(
        encoding="utf-8"
    )
    assert "workflow_dispatch:" in text
    assert "tags:" in text
    assert "- 'judge-drain-*'" in text
    assert "group: blog-aggregator-publish" in text
    assert "cancel-in-progress: false" in text
    assert "cancel-in-progress: true" not in text
    assert "permissions:\n  contents: write" in text
    assert "timeout-minutes: 180" in text
    assert "ref: main" in text
    assert "blog-aggregate judge" in text
    assert "--push" in text
    assert "--judge-limit 500" in text
    assert "--judge-max-minutes 15" in text
    assert "blog-aggregate build" in text
    assert "构建输出里没有 JSON 摘要" in text
    assert "load_sources(\"sources.toml\")" in text
    assert "sources != 343" not in text
    assert "blog-aggregate publish" not in text
    assert "blog-aggregate collect" not in text
    assert "连续两批没有新判定" in text
    assert "_sync_site_branch" in text
    publish = WORKFLOW_PATH.read_text(encoding="utf-8")
    assert publish.count("group: blog-aggregator-publish") == 1
    assert "schedule:" in publish


def test_ci_workflow_is_read_only() -> None:
    text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(
        encoding="utf-8"
    )
    assert "contents: read" in text
    assert "contents: write" not in text
    assert "site-branch" not in text
    assert "blog-aggregate publish" not in text
    assert "python -m pytest" in text
    assert "pnpm --dir web check" in text
    assert "pnpm --dir web test" in text
    assert "pnpm --dir web build" in text


def test_publish_creates_orphan_branches_then_pushes_increment(
    tmp_path: Path, remote_repo: dict[str, Path]
) -> None:
    repo = remote_repo["repo"]
    bare = remote_repo["bare"]
    sources = load_sources(repo / "sources.toml")
    summary_path = tmp_path / "summary.md"

    first = run_publish(
        repo=repo,
        data_dir=repo / "data-branch",
        out_dir=repo / "_site",
        sources=sources,
        summary_path=summary_path,
        site_dir=repo / "site-branch",
        site_branch="site",
        now="2026-12-06T02:00:00Z",
        max_workers=2,
        fetcher=fetcher_for(
            {"alpha": [ALPHA_ONE]},
            failures={"beta": "HTTP 403"},
        ),
    )

    assert first.data_branch.created
    assert first.data_commit is not None
    assert first.collect_exit_code == 1
    assert first.collect.added_count == 1
    assert first.collect.fetched_count == 1
    assert first.build.home_entries == 1
    assert ALPHA_ONE.title in (repo / "_site" / "index.html").read_text(
        encoding="utf-8"
    )
    assert first.build.source_pages == 2
    assert first.site_branch == "site"
    assert first.site_branch_created
    assert first.site_commit is not None

    first_clone = clone_data(bare, tmp_path / "data-first")
    assert (first_clone / "entries.db").is_file()
    assert not (first_clone / "verdicts.jsonl").exists()
    assert entries_by_url(first_clone / "entries.db") == {
        ALPHA_ONE.url: (ALPHA_ONE.title, 1)
    }
    assert (
        git(["rev-list", "--count", "HEAD"], cwd=first_clone).stdout.strip()
        == "1"
    )
    assert git(
        ["ls-tree", "-r", "--name-only", "HEAD"], cwd=first_clone
    ).stdout.split() == ["entries.db"]
    assert not (first_clone / ".blog-aggregator-data-worktree").exists()
    assert commit_data_branch(first.data_branch, message="noop") is None

    first_site = clone_branch(bare, "site", tmp_path / "site-first")
    first_site_files = git(
        ["ls-tree", "-r", "--name-only", "HEAD"], cwd=first_site
    ).stdout.split()
    assert {
        ".nojekyll",
        "_headers",
        "index.html",
        "sources/index.html",
        "sources/alpha.html",
        "sources/beta.html",
    }.issubset(set(first_site_files))
    assert any(
        name.startswith("_astro/") and name.endswith(".css")
        for name in first_site_files
    )
    assert "style.css" not in first_site_files
    assert "app.js" not in first_site_files
    published_home = (first_site / "index.html").read_text(encoding="utf-8")
    assert 'href="./_astro/' in published_home
    published_headers = (first_site / "_headers").read_text(encoding="utf-8")
    assert "/_astro/*\n" in published_headers
    assert ".blog-aggregator-data-worktree" not in first_site_files
    assert (
        git(["rev-list", "--count", "HEAD"], cwd=first_site).stdout.strip()
        == "1"
    )
    assert ALPHA_ONE.title in (
        first_site / "sources" / "alpha.html"
    ).read_text(encoding="utf-8")

    assert (repo / "_site" / "index.html").is_file()
    assert (repo / "_site" / "sources" / "index.html").is_file()
    assert ALPHA_ONE.title in (
        repo / "_site" / "sources" / "alpha.html"
    ).read_text(encoding="utf-8")
    first_summary = summary_path.read_text(encoding="utf-8")
    assert "| 源 | 2（成功 1 / 失败 1） |" in first_summary
    assert "| 条目 | 抓取 1 / 新增 1 |" in first_summary
    assert "| site 分支 | 新建并推送" in first_summary
    assert "源失败: Beta Engineering: HTTP 403" in first_summary

    llm_clone = clone_data(bare, tmp_path / "llm-writer")
    git(["config", "user.name", "llm"], cwd=llm_clone)
    git(["config", "user.email", "llm@example.com"], cwd=llm_clone)
    (llm_clone / "verdicts.jsonl").write_text(
        json.dumps(
            {
                "url": ALPHA_ONE.url,
                "verdict": "drop",
                "reason": "营销稿",
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    git(["add", "verdicts.jsonl"], cwd=llm_clone)
    git(["commit", "-m", "verdict"], cwd=llm_clone)
    git(["push", "origin", "HEAD:data"], cwd=llm_clone)

    site_writer = clone_branch(bare, "site", tmp_path / "site-writer")
    git(["config", "user.name", "site"], cwd=site_writer)
    git(["config", "user.email", "site@example.com"], cwd=site_writer)
    (site_writer / "sources" / "removed-source.html").write_text(
        "stale\n", encoding="utf-8"
    )
    git(["add", "sources/removed-source.html"], cwd=site_writer)
    git(["commit", "-m", "stale source"], cwd=site_writer)
    git(["push", "origin", "HEAD:site"], cwd=site_writer)

    second = run_publish(
        repo=repo,
        data_dir=repo / "data-branch",
        out_dir=repo / "_site",
        sources=sources,
        summary_path=summary_path,
        site_dir=repo / "site-branch",
        site_branch="site",
        now="2026-12-07T02:00:00Z",
        max_workers=2,
        fetcher=fetcher_for(
            {"alpha": [ALPHA_ONE, ALPHA_TWO], "beta": [BETA_ONE]}
        ),
    )

    assert not second.data_branch.created
    assert second.collect_exit_code == 0
    assert second.collect.added_count == 2
    assert second.build.home_entries == 2
    assert second.data_commit is not None
    assert second.data_commit != first.data_commit
    assert second.site_branch == "site"
    assert not second.site_branch_created
    assert second.site_commit is not None

    second_clone = clone_data(bare, tmp_path / "data-second")
    assert (second_clone / "verdicts.jsonl").is_file()
    assert entries_by_url(second_clone / "entries.db") == {
        ALPHA_ONE.url: (ALPHA_ONE.title, 1),
        ALPHA_TWO.url: (ALPHA_TWO.title, 0),
        BETA_ONE.url: (BETA_ONE.title, 1),
    }
    changed_files = git(
        ["show", "--name-only", "--pretty=format:", "HEAD"],
        cwd=second_clone,
    ).stdout.split()
    assert changed_files == ["entries.db"]
    assert (
        git(["rev-list", "--count", "HEAD"], cwd=second_clone).stdout.strip()
        == "3"
    )

    home_html = (repo / "_site" / "index.html").read_text(encoding="utf-8")
    assert ALPHA_TWO.title in home_html
    assert BETA_ONE.title in home_html
    assert ALPHA_ONE.title not in home_html
    alpha_html = (repo / "_site" / "sources" / "alpha.html").read_text(
        encoding="utf-8"
    )
    assert "营销稿" in alpha_html

    second_site = clone_branch(bare, "site", tmp_path / "site-second")
    second_site_files = git(
        ["ls-tree", "-r", "--name-only", "HEAD"], cwd=second_site
    ).stdout.split()
    assert ".blog-aggregator-data-worktree" not in second_site_files
    assert "sources/removed-source.html" not in second_site_files
    assert "_headers" in second_site_files
    assert "style.css" not in second_site_files
    assert "app.js" not in second_site_files
    assert not (second_site / "sources" / "removed-source.html").exists()
    second_home_html = (second_site / "index.html").read_text(
        encoding="utf-8"
    )
    assert ALPHA_TWO.title in second_home_html
    assert BETA_ONE.title in second_home_html
    assert ALPHA_ONE.title not in second_home_html
    second_alpha_html = (second_site / "sources" / "alpha.html").read_text(
        encoding="utf-8"
    )
    assert "营销稿" in second_alpha_html
    assert (
        git(["rev-list", "--count", "HEAD"], cwd=second_site).stdout.strip()
        == "3"
    )

    second_summary = summary_path.read_text(encoding="utf-8")
    assert "| 源 | 2（成功 2 / 失败 0） |" in second_summary
    assert "| 条目 | 抓取 3 / 新增 2 |" in second_summary
    assert "data 分支 | `data` 更新并推送" in second_summary
    assert "| site 分支 | 更新并推送" in second_summary

    unchanged = run_publish(
        repo=repo,
        data_dir=repo / "data-branch",
        out_dir=repo / "_site",
        sources=sources,
        summary_path=summary_path,
        site_dir=repo / "site-branch",
        site_branch="site",
        now="2026-12-07T02:00:00Z",
        max_workers=2,
        fetcher=fetcher_for(
            {"alpha": [ALPHA_ONE, ALPHA_TWO], "beta": [BETA_ONE]}
        ),
    )

    assert unchanged.collect.added_count == 0
    assert unchanged.site_commit is None
    assert not unchanged.site_branch_created
    unchanged_site = clone_branch(bare, "site", tmp_path / "site-unchanged")
    assert (
        git(
            ["rev-list", "--count", "HEAD"], cwd=unchanged_site
        ).stdout.strip()
        == "3"
    )
    unchanged_summary = summary_path.read_text(encoding="utf-8")
    assert "| site 分支 | `site` 无变化 |" in unchanged_summary
    assert "| 判定 | 未启用 |" in unchanged_summary


def _feed_fetcher(document):
    return ArticleContent(text=document.title, input_source="feed")


class _KeepJudge:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def ensure_available(self) -> None:
        return None

    def complete(self, *, system_prompt: str, user_prompt: str) -> str:
        self.prompts.append(user_prompt)
        return json.dumps(
            {
                "verdict": "keep",
                "reason": "有深入的工程细节",
                "topics": ["数据库"],
                "title_zh": "阿尔法的数据库实践",
            },
            ensure_ascii=False,
        )

    def close(self) -> None:
        return None


def test_publish_judges_new_entries_before_building_site(
    tmp_path: Path, remote_repo: dict[str, Path]
) -> None:
    repo = remote_repo["repo"]
    bare = remote_repo["bare"]
    sources = load_sources(repo / "sources.toml")
    judge = _KeepJudge()

    result = run_publish(
        repo=repo,
        data_dir=repo / "data-branch",
        out_dir=repo / "_site",
        sources=sources,
        summary_path=tmp_path / "summary.md",
        site_dir=repo / "site-branch",
        site_branch="site",
        now="2026-12-07T02:00:00Z",
        max_workers=2,
        fetcher=fetcher_for({"alpha": [ALPHA_ONE], "beta": []}),
        judge=True,
        judge_model="deepseek-flash",
        judge_client=judge,
        judge_article_fetcher=_feed_fetcher,
    )

    assert result.judge_attempted
    assert result.judge_written == 1
    assert result.judge_warning is None
    assert result.data_commit is not None
    assert result.verdicts_commit is not None
    assert result.verdicts_commit != result.data_commit
    assert any(ALPHA_ONE.url in prompt for prompt in judge.prompts)

    cloned = clone_data(bare, tmp_path / "judged-data")
    messages = git(
        ["log", "--format=%s"], cwd=cloned
    ).stdout.splitlines()
    assert messages[0].startswith("verdicts:")
    assert messages[1].startswith("data:")
    names = set(
        git(
            ["ls-tree", "-r", "--name-only", "HEAD"], cwd=cloned
        ).stdout.split()
    )
    assert names == {"entries.db", "verdicts.jsonl"}
    record = json.loads(
        (cloned / "verdicts.jsonl").read_text(encoding="utf-8")
    )
    assert record["url"] == ALPHA_ONE.url
    assert record["topics"] == ["数据库"]
    assert record["title_zh"] == "阿尔法的数据库实践"
    assert record["model"] == "deepseek-flash"
    assert record["prompt_version"] == "v4"

    site = clone_branch(bare, "site", tmp_path / "judged-site")
    home = (site / "index.html").read_text(encoding="utf-8")
    assert "阿尔法的数据库实践" in home
    assert "数据库" in home
    assert "未判定" not in home
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "| 判定 | 新增 1 条 |" in summary
    assert f"verdicts 提交 `{result.verdicts_commit[:7]}`" in summary


def test_publish_keeps_partial_verdicts_when_judge_returns_402(
    tmp_path: Path, remote_repo: dict[str, Path], monkeypatch
) -> None:
    repo = remote_repo["repo"]
    bare = remote_repo["bare"]
    sources = load_sources(repo / "sources.toml")
    secret = "sk-test-secret-value"
    monkeypatch.delenv("JUDGE_API_KEY", raising=False)
    posts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == f"Bearer {secret}"
        if request.method == "GET":
            return httpx.Response(200, json={"data": []})
        body = json.loads(request.content.decode())
        assert body["thinking"] == {"type": "disabled"}
        assert body["max_tokens"] == 512
        posts["n"] += 1
        if posts["n"] == 1:
            content = json.dumps(
                {
                    "verdict": "keep",
                    "reason": "工程细节充分",
                    "topics": ["数据库"],
                    "title_zh": "第一篇译题",
                },
                ensure_ascii=False,
            )
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": content}}]},
            )
        return httpx.Response(402, text=f"payment required {secret}")

    client = MagpieClient(
        base_url="https://api.deepseek.com",
        model="deepseek-flash",
        api_key=secret,
        disable_thinking=True,
        max_tokens=512,
        transport=httpx.MockTransport(handler),
    )
    result = run_publish(
        repo=repo,
        data_dir=repo / "data-branch",
        out_dir=repo / "_site",
        sources=sources,
        summary_path=tmp_path / "summary.md",
        site_dir=repo / "site-branch",
        now="2026-12-07T02:00:00Z",
        max_workers=2,
        fetcher=fetcher_for(
            {"alpha": [ALPHA_ONE, ALPHA_TWO], "beta": []}
        ),
        judge=True,
        judge_concurrency=1,
        judge_client=client,
        judge_article_fetcher=_feed_fetcher,
    )

    assert result.data_commit is not None
    assert result.judge_written == 1
    assert result.verdicts_commit is not None
    assert result.judge_warning is not None
    assert "HTTP 402" in result.judge_warning
    assert secret not in result.judge_warning
    assert secret not in result.summary
    assert result.site_commit is not None

    cloned = clone_data(bare, tmp_path / "partial-data")
    lines = [
        line
        for line in (cloned / "verdicts.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    assert len(lines) == 1
    assert entries_by_url(cloned / "entries.db")[ALPHA_TWO.url][0] == (
        ALPHA_TWO.title
    )
    home = (repo / "_site" / "index.html").read_text(encoding="utf-8")
    assert "第一篇译题" in home
    assert ALPHA_TWO.title in home
    assert "未判定" not in home
    entries_payload = json.loads(
        (repo / "_site" / "data" / "entries.json").read_text(encoding="utf-8")
    )
    by_title = {row[0]: row for row in entries_payload["entries"]}
    assert by_title[ALPHA_TWO.title][7] & 2
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert secret not in summary
    assert "LLM 判定中止" in summary


def test_publish_skips_remote_judge_when_api_key_missing(
    tmp_path: Path, remote_repo: dict[str, Path], monkeypatch
) -> None:
    repo = remote_repo["repo"]
    bare = remote_repo["bare"]
    sources = load_sources(repo / "sources.toml")
    monkeypatch.delenv("JUDGE_API_KEY", raising=False)
    monkeypatch.delenv("JUDGE_BASE_URL", raising=False)

    def boom(*args, **kwargs):
        raise AssertionError("missing key must not construct a client")

    monkeypatch.setattr("blog_aggregator.judge.MagpieClient", boom)
    result = run_publish(
        repo=repo,
        data_dir=repo / "data-branch",
        out_dir=repo / "_site",
        sources=sources,
        summary_path=tmp_path / "summary.md",
        site_dir=repo / "site-branch",
        now="2026-12-07T02:00:00Z",
        max_workers=2,
        fetcher=fetcher_for({"alpha": [ALPHA_ONE], "beta": []}),
        judge=True,
        judge_base_url="https://api.deepseek.com",
        judge_api_key=None,
    )

    assert result.data_commit is not None
    assert result.verdicts_commit is None
    assert result.judge_attempted is False
    assert result.judge_warning is not None
    assert "JUDGE_API_KEY 未配置" in result.judge_warning
    assert result.site_commit is not None
    assert result.build.home_entries == 1
    cloned = clone_data(bare, tmp_path / "skipped-data")
    assert (cloned / "entries.db").is_file()
    assert not (cloned / "verdicts.jsonl").exists()
    home = (repo / "_site" / "index.html").read_text(encoding="utf-8")
    assert ALPHA_ONE.title in home
    assert "未判定" not in home
    entries_payload = json.loads(
        (repo / "_site" / "data" / "entries.json").read_text(encoding="utf-8")
    )
    assert entries_payload["entries"][0][7] & 2
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "JUDGE_API_KEY 未配置" in summary


def test_publish_continues_when_judge_probe_is_unauthorized(
    tmp_path: Path, remote_repo: dict[str, Path]
) -> None:
    repo = remote_repo["repo"]
    sources = load_sources(repo / "sources.toml")

    class Rejecting:
        def ensure_available(self) -> None:
            raise JudgeCredentialError(
                "magpie 不可用（https://api.deepseek.com）: HTTP 401: unauthorized"
            )

        def complete(self, *, system_prompt: str, user_prompt: str) -> str:
            raise AssertionError("probe failure must not judge entries")

        def close(self) -> None:
            return None

    result = run_publish(
        repo=repo,
        data_dir=repo / "data-branch",
        out_dir=repo / "_site",
        sources=sources,
        now="2026-12-07T02:00:00Z",
        max_workers=2,
        fetcher=fetcher_for({"alpha": [ALPHA_ONE], "beta": []}),
        judge=True,
        judge_client=Rejecting(),
    )

    assert result.data_commit is not None
    assert result.judge_written == 0
    assert result.verdicts_commit is None
    assert result.judge_warning is not None
    assert "HTTP 401" in result.judge_warning
    assert result.build.home_entries == 1


def test_publish_stops_before_site_sync_when_astro_build_fails(
    tmp_path: Path, remote_repo: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = remote_repo["repo"]
    bare = remote_repo["bare"]
    sources = load_sources(repo / "sources.toml")

    def boom(*_args, **_kwargs):
        raise ValueError("Astro 构建失败（退出码 1），已中止，不会发布残缺站点")

    monkeypatch.setattr("blog_aggregator.publish.build_site", boom)
    with pytest.raises(PublishError, match="不会发布残缺站点"):
        run_publish(
            repo=repo,
            data_dir=repo / "data-branch",
            out_dir=repo / "_site",
            sources=sources,
            site_dir=repo / "site-branch",
            site_branch="site",
            now="2026-12-07T02:00:00Z",
            max_workers=2,
            fetcher=fetcher_for({"alpha": [ALPHA_ONE], "beta": []}),
        )
    assert not (bare / "refs" / "heads" / "site").exists()
    assert not (repo / "_site" / "index.html").exists()
