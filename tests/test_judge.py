import json
import logging
import subprocess
import threading
import time
from email.utils import formatdate
from pathlib import Path

import httpx
import pytest

import blog_aggregator.judge as judge_module
from blog_aggregator import cli
from blog_aggregator.catalog import Source, save_sources
from blog_aggregator.collect import run_collect
from blog_aggregator.judge import (
    DEFAULT_BASE_URL,
    DEFAULT_CONCURRENCY,
    DEFAULT_MODEL,
    ArticleContent,
    JudgeCredentialError,
    JudgeDocument,
    JudgeResponseError,
    JudgeRunResult,
    MagpieClient,
    MagpieUnavailableError,
    eval_judge,
    fetch_article_text,
    parse_judge_response,
    resolve_judge_config,
    run_judge,
    run_judge_data_branch,
    write_eval_report,
)
from blog_aggregator.models import Entry
from blog_aggregator.publish import (
    DB_NAME,
    VERDICTS_NAME,
    commit_paths,
    prepare_data_branch,
)
from blog_aggregator.site import build_site
from blog_aggregator.store import Store
from blog_aggregator.verdicts import load_verdicts

FIRST = "2026-12-06T00:00:00Z"
SECOND = "2026-12-07T00:00:00Z"


class FakeLLM:
    def __init__(
        self,
        *,
        fail_urls: set[str] | None = None,
        unavailable_urls: set[str] | None = None,
        latency: float = 0.0,
        reason: str = "有深入的工程细节",
    ) -> None:
        self.fail_urls = set(fail_urls or ())
        self.unavailable_urls = set(unavailable_urls or ())
        self.latency = latency
        self.reason = reason
        self.calls: list[str] = []
        self.active = 0
        self.max_active = 0
        self._lock = threading.Lock()

    def ensure_available(self) -> None:
        return None

    def complete(self, *, system_prompt: str, user_prompt: str) -> str:
        with self._lock:
            self.calls.append(user_prompt)
            self.active += 1
            self.max_active = max(self.max_active, self.active)
        try:
            if self.latency:
                time.sleep(self.latency)
            if any(url in user_prompt for url in self.fail_urls):
                raise JudgeResponseError("temporary parse failure")
            if any(
                url in user_prompt
                for url in self.unavailable_urls
            ):
                raise MagpieUnavailableError(
                    "magpie chat/completions HTTP 500: "
                    "temporarily unavailable"
                )
            return json.dumps(
                {
                    "verdict": "keep",
                    "reason": self.reason,
                    "topics": ["数据库", "性能优化"],
                },
                ensure_ascii=False,
            )
        finally:
            with self._lock:
                self.active -= 1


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
            f"{(result.stderr or result.stdout).strip()}"
        )
    return result


def make_remote_repo(
    tmp_path: Path, source: Source
) -> tuple[Path, Path, Path]:
    bare = tmp_path / "remote.git"
    repo = tmp_path / "repo"
    git(["init", "--bare", str(bare)], cwd=tmp_path)
    git(["init", "-b", "main", str(repo)], cwd=tmp_path)
    git(["config", "user.name", "test"], cwd=repo)
    git(["config", "user.email", "test@example.com"], cwd=repo)
    if Path("/dev/null").exists():
        git(["config", "core.hooksPath", "/dev/null"], cwd=repo)

    sources_path = repo / "sources.toml"
    save_sources(sources_path, (source,))
    (repo / "README.md").write_text("test repo\n", encoding="utf-8")
    git(["add", "."], cwd=repo)
    git(["commit", "-m", "initial"], cwd=repo)
    git(["remote", "add", "origin", str(bare)], cwd=repo)
    git(["push", "origin", "main"], cwd=repo)
    return bare, repo, sources_path


def seed_data_branch(
    repo: Path,
    source: Source,
    entries: list[Entry],
    *,
    verdicts: list[dict] | None = None,
) -> Path:
    data = prepare_data_branch(repo, repo / "seed-data")
    with Store(data.path / DB_NAME) as store:
        store.save_source_result(
            source.id,
            entries,
            fetched_at=FIRST,
        )
    paths = [DB_NAME]
    if verdicts is not None:
        (data.path / VERDICTS_NAME).write_text(
            "".join(
                json.dumps(record, ensure_ascii=False) + "\n"
                for record in verdicts
            ),
            encoding="utf-8",
        )
        paths.append(VERDICTS_NAME)
    commit_paths(data, paths, message="seed data")
    return data.path


def remote_head(bare: Path) -> str:
    return git(
        ["rev-parse", "refs/heads/data"], cwd=bare
    ).stdout.strip()


def clone_data(bare: Path, dest: Path) -> Path:
    git(
        [
            "clone",
            "--quiet",
            "--branch",
            "data",
            "--single-branch",
            str(bare),
            str(dest),
        ],
        cwd=dest.parent,
    )
    return dest


def make_entry(index: int, *, source: str = "Alpha") -> Entry:
    return Entry(
        title=f"Article {index}",
        url=f"https://alpha.example/{index}",
        published_at="2026-12-01T00:00:00Z",
        source=source,
    )


def test_fetch_article_text_and_feed_fallback() -> None:
    article_html = b"""
    <html>
      <head>
        <script>window.secret = "script noise";</script>
        <style>.hidden { display: none; }</style>
      </head>
      <body>
        <header>site header noise</header>
        <nav>navigation noise</nav>
        <article>
          <h1>Designing a replicated database</h1>
          <p>We compare quorum writes with asynchronous replication.</p>
        </article>
        <footer>footer noise</footer>
      </body>
    </html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if "http-error" in str(request.url):
            return httpx.Response(503)
        if "empty" in str(request.url):
            return httpx.Response(
                200,
                content=b"<html><script>nothing</script></html>",
            )
        if "bad-encoding" in str(request.url):
            return httpx.Response(200, content=b"\xff\xfe\xfa")
        return httpx.Response(200, content=article_html)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    content = fetch_article_text(
        "https://example.com/article",
        title="Replication",
        summary="<p>Summary &amp; details</p>",
        categories=("Databases", "Infrastructure"),
        http_client=http,
    )

    assert content.input_source == "article"
    assert "Designing a replicated database" in content.text
    assert "quorum writes" in content.text
    for noise in ("script noise", "site header noise", "navigation noise"):
        assert noise not in content.text

    for url in (
        "https://example.com/http-error",
        "https://example.com/empty",
        "https://example.com/bad-encoding",
    ):
        fallback = fetch_article_text(
            url,
            title="Fallback title",
            summary="<p>Summary &amp; details</p>",
            categories=("Databases", "Infrastructure"),
            http_client=http,
        )
        assert fallback.input_source == "feed"
        assert "标题：Fallback title" in fallback.text
        assert "Summary & details" in fallback.text
        assert "Databases、Infrastructure" in fallback.text

    decision = parse_judge_response(
        """
        ```json
        {"verdict": "DROP", "reason": "发布公告",
         "topics": ["postgres", "  性能优化  ", "nope", "debugging", "rails"]}
        ```
        """,
        input_source="article",
    )
    assert decision.verdict == "drop"
    assert decision.topics == ("PostgreSQL", "性能优化", "调试")


def test_run_judge_is_resumable_and_skips_imported_backfill(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    legacy = Source(
        id="legacy",
        name="Legacy",
        kind="feed",
        url="https://legacy.example/feed",
        judge_backfill=True,
    )
    imported = Source(
        id="imported",
        name="Imported",
        kind="feed",
        url="https://imported.example/feed",
        judge_backfill=False,
    )
    legacy_entries = [
        Entry(
            f"Legacy {index}",
            f"https://legacy.example/{index}",
            "2026-12-01T00:00:00Z",
            "Legacy",
        )
        for index in range(6)
    ]
    imported_entries = [
        Entry(
            f"Imported {index}",
            f"https://imported.example/{index}",
            "2026-12-01T00:00:00Z",
            "Imported",
        )
        for index in range(2)
    ]

    def fetcher(source: Source) -> list[Entry]:
        return (
            legacy_entries if source.id == "legacy" else imported_entries
        )

    run_collect(
        db_path,
        sources=(legacy, imported),
        fetcher=fetcher,
        now=FIRST,
        max_workers=2,
    )
    bad_url = "https://legacy.example/3"
    fake = FakeLLM(fail_urls={bad_url}, latency=0.03)

    def article_fetcher(document) -> ArticleContent:
        return ArticleContent(
            text=f"正文 {document.url}",
            input_source="article",
        )

    first = run_judge(
        db_path,
        verdicts_path,
        sources=(legacy, imported),
        model="fake-model",
        concurrency=4,
        magpie_client=fake,
        article_fetcher=article_fetcher,
    )

    assert first.candidates == 6
    assert first.written == 5
    assert len(first.errors) == 1
    assert 2 <= fake.max_active <= 4
    first_lines = verdicts_path.read_text(encoding="utf-8").splitlines()
    assert len(first_lines) == 5
    records = [json.loads(line) for line in first_lines]
    for record in records:
        assert record["verdict"] == "keep"
        assert 1 <= len(record["topics"]) <= 3
        assert record["model"] == "fake-model"
        assert record["prompt_version"] == "v4"
        assert record["input_source"] == "article"
        assert record["judged_at"]
    assert all("imported.example" not in prompt for prompt in fake.calls)
    assert bad_url not in load_verdicts(verdicts_path)

    with verdicts_path.open("a", encoding="utf-8") as handle:
        handle.write('{"url":"interrupted-partial-line"')

    fake.fail_urls.clear()
    fake.calls.clear()
    fake.max_active = 0
    second = run_judge(
        db_path,
        verdicts_path,
        sources=(legacy, imported),
        model="fake-model",
        concurrency=4,
        magpie_client=fake,
        article_fetcher=article_fetcher,
    )

    assert second.candidates == 1
    assert second.written == 1
    assert second.errors == ()
    assert len(fake.calls) == 1
    assert bad_url in fake.calls[0]
    final = load_verdicts(verdicts_path)
    assert {verdict.url for verdict in final.values()} == {
        entry.url for entry in legacy_entries
    }
    assert len(final) == 6
    assert json.loads(verdicts_path.read_text(encoding="utf-8").splitlines()[-1])


def test_order_judge_candidates_puts_newest_first_and_undated_last() -> None:
    rows = [
        {"url": "https://example.com/old", "published_at": "2020-01-01T00:00:00Z"},
        {"url": "https://example.com/none", "published_at": ""},
        {"url": "https://example.com/new", "published_at": "2026-12-01T00:00:00Z"},
        {"url": "https://example.com/missing", "published_at": None},
        {"url": "https://example.com/mid", "published_at": "2024-06-01T00:00:00Z"},
    ]
    ordered = judge_module.order_judge_candidates(rows)
    assert [row["url"] for row in ordered] == [
        "https://example.com/new",
        "https://example.com/mid",
        "https://example.com/old",
        "https://example.com/missing",
        "https://example.com/none",
    ]


def _budget_source() -> Source:
    return Source(
        id="budget",
        name="Budget",
        kind="feed",
        url="https://budget.example/feed",
        judge_backfill=True,
    )


def _collect_dated(db_path: Path, posts: list[tuple[str, str]]) -> None:
    source = _budget_source()
    entries = [
        Entry(url.rsplit("/", 1)[-1], url, published_at, "Budget")
        for url, published_at in posts
    ]
    run_collect(
        db_path,
        sources=(source,),
        fetcher=lambda _source: entries,
        now=FIRST,
        max_workers=1,
    )


def test_run_judge_limit_takes_newest_and_resumes(tmp_path: Path) -> None:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    posts = [
        ("https://budget.example/old", "2020-01-01T00:00:00Z"),
        ("https://budget.example/undated", ""),
        ("https://budget.example/new", "2026-12-01T00:00:00Z"),
        ("https://budget.example/mid", "2024-06-01T00:00:00Z"),
    ]
    _collect_dated(db_path, posts)
    source = _budget_source()
    fake = FakeLLM()

    def article_fetcher(document) -> ArticleContent:
        return ArticleContent(text=f"正文 {document.url}", input_source="article")

    first = run_judge(
        db_path,
        verdicts_path,
        sources=(source,),
        model="fake-model",
        concurrency=2,
        limit=2,
        magpie_client=fake,
        article_fetcher=article_fetcher,
    )
    assert first.candidates == 2
    assert first.written == 2
    assert first.eligible == 4
    assert first.deferred == 2
    judged = {verdict.url for verdict in load_verdicts(verdicts_path).values()}
    assert judged == {
        "https://budget.example/new",
        "https://budget.example/mid",
    }

    second = run_judge(
        db_path,
        verdicts_path,
        sources=(source,),
        model="fake-model",
        concurrency=2,
        limit=2,
        magpie_client=fake,
        article_fetcher=article_fetcher,
    )
    assert second.written == 2
    assert second.deferred == 0
    assert {verdict.url for verdict in load_verdicts(verdicts_path).values()} == {
        url for url, _published in posts
    }


def test_run_judge_time_budget_keeps_inflight_verdicts(tmp_path: Path) -> None:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    posts = [
        ("https://budget.example/2026", "2026-12-01T00:00:00Z"),
        ("https://budget.example/2025", "2025-06-01T00:00:00Z"),
        ("https://budget.example/2024", "2024-01-01T00:00:00Z"),
        ("https://budget.example/undated", ""),
    ]
    _collect_dated(db_path, posts)
    state = {"now": 0.0}
    clock_lock = threading.Lock()
    both_started = threading.Event()

    class HoldLLM:
        def __init__(self) -> None:
            self.started = 0
            self.lock = threading.Lock()

        def ensure_available(self) -> None:
            return None

        def complete(self, *, system_prompt: str, user_prompt: str) -> str:
            del system_prompt
            with self.lock:
                self.started += 1
                if self.started >= 2:
                    both_started.set()
            assert both_started.wait(5)
            with clock_lock:
                state["now"] = 20 * 60
            return json.dumps(
                {
                    "verdict": "keep",
                    "reason": "有深入的工程细节",
                    "topics": ["数据库"],
                },
                ensure_ascii=False,
            )

    def clock() -> float:
        with clock_lock:
            return state["now"]

    first = run_judge(
        db_path,
        verdicts_path,
        sources=(_budget_source(),),
        model="fake-model",
        concurrency=2,
        max_minutes=15,
        magpie_client=HoldLLM(),
        article_fetcher=lambda document: ArticleContent(
            text=f"正文 {document.url}",
            input_source="article",
        ),
        monotonic=clock,
    )
    assert first.written == 2
    assert first.errors == ()
    assert first.deferred == 2
    kept = {verdict.url for verdict in load_verdicts(verdicts_path).values()}
    assert kept == {
        "https://budget.example/2026",
        "https://budget.example/2025",
    }
    lines = [
        line
        for line in verdicts_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(lines) == 2

    second = run_judge(
        db_path,
        verdicts_path,
        sources=(_budget_source(),),
        model="fake-model",
        concurrency=2,
        magpie_client=FakeLLM(),
        article_fetcher=lambda document: ArticleContent(
            text=f"正文 {document.url}",
            input_source="article",
        ),
    )
    assert second.written == 2
    assert {verdict.url for verdict in load_verdicts(verdicts_path).values()} == {
        url for url, _published in posts
    }


def test_magpie_complete_retries_transient_5xx() -> None:
    attempts = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return httpx.Response(
                503,
                text="the model provider is temporarily unavailable",
            )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "ok"}}]},
        )

    client = MagpieClient(
        transport=httpx.MockTransport(handler),
        retry_delay=0.25,
        sleep=sleeps.append,
    )
    with client:
        result = client.complete(
            system_prompt="system",
            user_prompt="user",
        )

    assert result == "ok"
    assert attempts == 3
    assert sleeps == [0.25, 0.25]


def test_magpie_complete_stops_after_transient_retries() -> None:
    attempts = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(500, text="temporarily unavailable")

    client = MagpieClient(
        transport=httpx.MockTransport(handler),
        retry_delay=0.1,
        sleep=sleeps.append,
    )
    with client, pytest.raises(
        MagpieUnavailableError, match="HTTP 500"
    ):
        client.complete(system_prompt="system", user_prompt="user")

    assert attempts == 3
    assert sleeps == [0.1, 0.1]


def test_magpie_complete_retries_connect_timeout() -> None:
    attempts = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise httpx.ConnectTimeout(
                "connect timed out", request=request
            )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "ok"}}]},
        )

    client = MagpieClient(
        transport=httpx.MockTransport(handler),
        retry_delay=0.1,
        sleep=sleeps.append,
    )
    with client:
        result = client.complete(
            system_prompt="system",
            user_prompt="user",
        )

    assert result == "ok"
    assert attempts == 2
    assert sleeps == [0.1]


def test_execute_judgments_tolerates_isolated_unavailable_error() -> None:
    class OccasionallyUnavailableLLM:
        def ensure_available(self) -> None:
            return None

        def complete(
            self, *, system_prompt: str, user_prompt: str
        ) -> str:
            if "alpha.example/0" in user_prompt:
                raise MagpieUnavailableError(
                    "magpie chat/completions HTTP 500: "
                    "temporarily unavailable"
                )
            return json.dumps(
                {
                    "verdict": "keep",
                    "reason": "工程细节",
                    "topics": ["engineering"],
                },
                ensure_ascii=False,
            )

    documents = [
        JudgeDocument(
            url=f"https://alpha.example/{index}",
            title=f"Article {index}",
            source="Alpha",
        )
        for index in range(3)
    ]
    successes: list[int] = []

    errors = judge_module._execute_judgments(
        documents,
        client=OccasionallyUnavailableLLM(),
        article_fetcher=lambda document: ArticleContent(
            text=f"正文 {document.url}",
            input_source="article",
        ),
        concurrency=1,
        on_success=lambda index, document, decision: successes.append(
            index
        ),
    )

    assert successes == [1, 2]
    assert len(errors) == 1
    assert errors[0].startswith("https://alpha.example/0: ")
    assert "HTTP 500" in errors[0]


def test_execute_judgments_aborts_on_consecutive_unavailable_errors() -> None:
    class UnavailableLLM:
        def __init__(self) -> None:
            self.calls = 0

        def ensure_available(self) -> None:
            return None

        def complete(
            self, *, system_prompt: str, user_prompt: str
        ) -> str:
            self.calls += 1
            raise MagpieUnavailableError(
                "magpie chat/completions HTTP 500: "
                "temporarily unavailable"
            )

    documents = [
        JudgeDocument(
            url=f"https://alpha.example/{index}",
            title=f"Article {index}",
            source="Alpha",
        )
        for index in range(5)
    ]
    client = UnavailableLLM()
    successes: list[int] = []

    with pytest.raises(MagpieUnavailableError, match="HTTP 500"):
        judge_module._execute_judgments(
            documents,
            client=client,
            article_fetcher=lambda document: ArticleContent(
                text=f"正文 {document.url}",
                input_source="article",
            ),
            concurrency=1,
            on_success=(
                lambda index, document, decision: successes.append(
                    index
                )
            ),
        )

    assert client.calls == 3
    assert successes == []


def test_execute_judgments_resets_unavailable_streak_after_success() -> None:
    class MostlyAvailableLLM:
        def ensure_available(self) -> None:
            return None

        def complete(
            self, *, system_prompt: str, user_prompt: str
        ) -> str:
            if any(
                f"alpha.example/{index}" in user_prompt
                for index in (0, 1)
            ):
                raise MagpieUnavailableError(
                    "magpie chat/completions HTTP 500: "
                    "temporarily unavailable"
                )
            return json.dumps(
                {
                    "verdict": "keep",
                    "reason": "工程细节",
                    "topics": ["engineering"],
                },
                ensure_ascii=False,
            )

    documents = [
        JudgeDocument(
            url=f"https://alpha.example/{index}",
            title=f"Article {index}",
            source="Alpha",
        )
        for index in range(4)
    ]
    successes: list[int] = []

    errors = judge_module._execute_judgments(
        documents,
        client=MostlyAvailableLLM(),
        article_fetcher=lambda document: ArticleContent(
            text=f"正文 {document.url}",
            input_source="article",
        ),
        concurrency=1,
        on_success=lambda index, document, decision: successes.append(
            index
        ),
    )

    assert successes == [2, 3]
    assert len(errors) == 2
    assert all("HTTP 500" in error for error in errors)


def test_magpie_unavailable_exits_without_push_or_verdict_change(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    source = Source(
        id="alpha",
        name="Alpha",
        kind="feed",
        url="https://alpha.example/feed",
        judge_backfill=True,
    )
    bare, repo, sources_path = make_remote_repo(tmp_path, source)
    first_entry = make_entry(1)
    second_entry = make_entry(2)
    seed = seed_data_branch(
        repo,
        source,
        [first_entry, second_entry],
        verdicts=[
            {
                "url": first_entry.url,
                "verdict": "keep",
                "reason": "工程文章",
            }
        ],
    )
    before = remote_head(bare)
    verdicts_before = (seed / VERDICTS_NAME).read_text(encoding="utf-8")

    def connect_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    real_client = judge_module.MagpieClient
    transport = httpx.MockTransport(connect_error)

    def unavailable_client(**kwargs):
        return real_client(**kwargs, transport=transport)

    monkeypatch.setattr(
        judge_module, "MagpieClient", unavailable_client
    )

    code = cli.main(
        [
            "judge",
            "--repo",
            str(repo),
            "--data-dir",
            str(repo / "judge-data"),
            "--sources",
            str(sources_path),
            "--push",
        ]
    )

    captured = capsys.readouterr()
    assert code == 2
    assert "magpie 不可用" in captured.err
    assert remote_head(bare) == before
    judge_worktree = repo / "judge-data"
    assert (
        judge_worktree / VERDICTS_NAME
    ).read_text(encoding="utf-8") == verdicts_before
    assert len(load_verdicts(judge_worktree / VERDICTS_NAME)) == 1


def test_judge_data_branch_pushes_only_verdicts(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    source = Source(
        id="alpha",
        name="Alpha",
        kind="feed",
        url="https://alpha.example/feed",
        judge_backfill=True,
    )
    bare, repo, sources_path = make_remote_repo(tmp_path, source)
    entries = [make_entry(1), make_entry(2)]
    seed_data_branch(repo, source, entries)
    seed_head = remote_head(bare)
    fake = FakeLLM()

    def fake_client(**kwargs):
        return fake

    def fake_article(url, **kwargs):
        return ArticleContent("从原文提取的工程内容", "article")

    monkeypatch.setattr(judge_module, "MagpieClient", fake_client)
    monkeypatch.setattr(
        judge_module, "fetch_article_text", fake_article
    )

    code = cli.main(
        [
            "judge",
            "--repo",
            str(repo),
            "--data-dir",
            str(repo / "judge-data"),
            "--sources",
            str(sources_path),
            "--push",
        ]
    )

    captured = capsys.readouterr()
    assert code == 0
    payload = json.loads(captured.out)
    assert payload["mode"] == "data"
    assert payload["written"] == 2
    assert payload["pushed"] is True
    assert remote_head(bare) != seed_head

    clone = clone_data(bare, tmp_path / "data-clone")
    assert (clone / DB_NAME).is_file()
    verdicts = load_verdicts(clone / VERDICTS_NAME)
    assert set(verdicts) == {entry.url for entry in entries}
    assert all(
        verdict.input_source == "article"
        for verdict in verdicts.values()
    )
    changed = git(
        ["show", "--name-only", "--pretty=format:", "HEAD"],
        cwd=clone,
    ).stdout.split()
    assert changed == [VERDICTS_NAME]


def test_judge_data_branch_preserves_unpushed_verdicts_across_retries(
    tmp_path: Path,
) -> None:
    source = Source(
        id="alpha",
        name="Alpha",
        kind="feed",
        url="https://alpha.example/feed",
        judge_backfill=True,
    )
    bare, repo, _ = make_remote_repo(tmp_path, source)
    entries = [make_entry(index) for index in range(4)]
    seed_data_branch(repo, source, entries)
    seed_head = remote_head(bare)
    judge_worktree = repo / "judge-data"
    article_fetcher = lambda document: ArticleContent(
        text=f"正文 {document.url}",
        input_source="article",
    )

    interrupted = FakeLLM(
        unavailable_urls={entry.url for entry in entries[1:]},
        reason="first run",
    )
    with pytest.raises(MagpieUnavailableError):
        run_judge_data_branch(
            repo=repo,
            data_dir=judge_worktree,
            sources=(source,),
            push=True,
            model="fake-model",
            concurrency=1,
            magpie_client=interrupted,
            article_fetcher=article_fetcher,
        )

    assert remote_head(bare) == seed_head
    assert set(
        load_verdicts(judge_worktree / VERDICTS_NAME)
    ) == {entries[0].url}

    resumed = FakeLLM(reason="second run")
    result = run_judge_data_branch(
        repo=repo,
        data_dir=judge_worktree,
        sources=(source,),
        push=True,
        model="fake-model",
        concurrency=1,
        magpie_client=resumed,
        article_fetcher=article_fetcher,
    )

    assert result.judge.written == 3
    assert result.pushed is True
    assert all(entries[0].url not in prompt for prompt in resumed.calls)
    clone = clone_data(bare, tmp_path / "resumed-clone")
    records = [
        json.loads(line)
        for line in (clone / VERDICTS_NAME).read_text(
            encoding="utf-8"
        ).splitlines()
    ]
    assert [record["url"] for record in records] == [
        entry.url for entry in entries
    ]
    assert records[0]["reason"] == "first run"
    assert all(record["reason"] == "second run" for record in records[1:])


def test_judge_data_branch_pushes_restored_verdicts_when_nothing_new(
    tmp_path: Path,
) -> None:
    source = Source(
        id="alpha",
        name="Alpha",
        kind="feed",
        url="https://alpha.example/feed",
        judge_backfill=True,
    )
    bare, repo, _ = make_remote_repo(tmp_path, source)
    first_entry = make_entry(1)
    second_entry = make_entry(2)
    seed_data_branch(
        repo,
        source,
        [first_entry, second_entry],
        verdicts=[
            {
                "url": first_entry.url,
                "verdict": "keep",
                "reason": "远端已有判定",
            }
        ],
    )
    seed_head = remote_head(bare)
    judge_worktree = repo / "judge-data"
    prepare_data_branch(repo, judge_worktree)
    with (judge_worktree / VERDICTS_NAME).open(
        "a", encoding="utf-8"
    ) as handle:
        handle.write(
            json.dumps(
                {
                    "url": first_entry.url,
                    "verdict": "drop",
                    "reason": "本地重复判定不应覆盖远端",
                },
                ensure_ascii=False,
            )
            + "\n"
        )
        handle.write(
            json.dumps(
                {
                    "url": second_entry.url,
                    "verdict": "keep",
                    "reason": "上次中断留下的未推送判定",
                },
                ensure_ascii=False,
            )
            + "\n"
        )

    fake = FakeLLM()
    result = run_judge_data_branch(
        repo=repo,
        data_dir=judge_worktree,
        sources=(source,),
        push=True,
        model="fake-model",
        magpie_client=fake,
        article_fetcher=lambda document: ArticleContent(
            text="should not be used",
            input_source="article",
        ),
    )

    assert result.judge.candidates == 0
    assert result.judge.written == 0
    assert result.data_commit is not None
    assert result.pushed is True
    assert fake.calls == []
    assert remote_head(bare) != seed_head

    clone = clone_data(bare, tmp_path / "restored-clone")
    records = [
        json.loads(line)
        for line in (clone / VERDICTS_NAME).read_text(
            encoding="utf-8"
        ).splitlines()
    ]
    assert [record["url"] for record in records] == [
        first_entry.url,
        second_entry.url,
    ]
    assert records[0]["reason"] == "远端已有判定"
    assert records[1]["reason"] == "上次中断留下的未推送判定"


def test_judge_verdicts_drive_site_visibility(tmp_path: Path) -> None:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    out_dir = tmp_path / "site"
    source = Source(
        id="alpha",
        name="Alpha Engineering",
        kind="feed",
        url="https://alpha.example/feed",
        judge_backfill=False,
    )
    seed = make_entry(0)
    keep = Entry(
        "Keep Database Internals",
        "https://alpha.example/keep",
        "2026-12-07T00:00:00Z",
        "Alpha Engineering",
        summary="B-tree and WAL implementation details.",
        categories=("Databases",),
    )
    drop = Entry(
        "Drop Product Announcement",
        "https://alpha.example/drop",
        "2026-12-07T01:00:00Z",
        "Alpha Engineering",
        summary="A shiny new product is available.",
        categories=("Product",),
    )

    def first_fetcher(source: Source) -> list[Entry]:
        return [seed]

    def second_fetcher(source: Source) -> list[Entry]:
        return [keep, drop]

    run_collect(
        db_path,
        sources=(source,),
        fetcher=first_fetcher,
        now=FIRST,
        max_workers=1,
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=second_fetcher,
        now=SECOND,
        max_workers=1,
    )

    class SiteLLM:
        def ensure_available(self) -> None:
            return None

        def complete(
            self, *, system_prompt: str, user_prompt: str
        ) -> str:
            if "Product Announcement" in user_prompt:
                return json.dumps(
                    {
                        "verdict": "drop",
                        "reason": "产品发布公告",
                        "topics": ["软件工程"],
                    },
                    ensure_ascii=False,
                )
            return json.dumps(
                {
                    "verdict": "keep",
                    "reason": "数据库内核细节充分",
                    "topics": ["database", "性能优化"],
                },
                ensure_ascii=False,
            )

    result = run_judge(
        db_path,
        verdicts_path,
        sources=(source,),
        model="fake-model",
        magpie_client=SiteLLM(),
        article_fetcher=lambda document: ArticleContent(
            text=f"{document.title} {document.summary or ''}",
            input_source="feed",
        ),
    )
    assert result.written == 2

    build_site(
        db_path,
        out_dir,
        verdicts_path=verdicts_path,
        sources=(source,),
    )

    index = (out_dir / "index.html").read_text(encoding="utf-8")
    assert keep.title in index
    assert drop.title not in index
    assert make_entry(0).title in index
    assert "未判定" not in index
    assert "存量" not in index
    assert "date-group" in index
    payload = json.loads(
        (out_dir / "data" / "entries.json").read_text(encoding="utf-8")
    )
    by_title = {row[0]: row for row in payload["entries"]}
    assert by_title[make_entry(0).title][7] & 2
    assert by_title[keep.title][7] & 4
    assert "数据库" in index
    assert "性能优化" in index

    page = (out_dir / "sources" / "alpha.html").read_text(
        encoding="utf-8"
    )
    details_at = page.index("<details")
    assert page.index(drop.title) > details_at
    assert "产品发布公告" in page
    assert "fake-model" in page
    assert "v4" in page
    assert "输入 feed" in page


def test_eval_judge_reports_accuracy_and_mismatches(
    tmp_path: Path,
) -> None:
    dataset = tmp_path / "eval.jsonl"
    records = [
        {
            "url": "https://eval.example/keep-1",
            "title": "Keep Database Internals",
            "source": "Eval",
            "categories": ["Databases"],
            "summary": "Deep storage engine details.",
            "label": "keep",
        },
        {
            "url": "https://eval.example/keep-2",
            "title": "Keep Product Marketing",
            "source": "Eval",
            "categories": ["Engineering"],
            "summary": "Mostly a product launch.",
            "label": "keep",
        },
        {
            "url": "https://eval.example/drop-1",
            "title": "Drop Release Announcement",
            "source": "Eval",
            "categories": ["Product"],
            "summary": "New release is available.",
            "label": "drop",
        },
        {
            "url": "https://eval.example/drop-2",
            "title": "Drop Changelog",
            "source": "Eval",
            "categories": ["Product"],
            "summary": "Patch notes for version 2.",
            "label": "drop",
        },
    ]
    dataset.write_text(
        "".join(
            json.dumps(record, ensure_ascii=False) + "\n"
            for record in records
        ),
        encoding="utf-8",
    )

    class EvalLLM:
        def __init__(self) -> None:
            self.prompts: list[str] = []

        def ensure_available(self) -> None:
            return None

        def complete(
            self, *, system_prompt: str, user_prompt: str
        ) -> str:
            self.prompts.append(user_prompt)
            if "Keep Database Internals" in user_prompt:
                return (
                    "```json\n"
                    '{"verdict":"keep","reason":"数据库细节",'
                    '"topics":["数据库"]}\n```'
                )
            if "Keep Product Marketing" in user_prompt:
                return json.dumps(
                    {
                        "verdict": "drop",
                        "reason": "营销稿",
                        "topics": ["软件工程"],
                    },
                    ensure_ascii=False,
                )
            if "Drop Release Announcement" in user_prompt:
                return json.dumps(
                    {
                        "verdict": "drop",
                        "reason": "发布公告",
                        "topics": ["软件工程"],
                    },
                    ensure_ascii=False,
                )
            return json.dumps(
                {
                    "verdict": "drop",
                    "reason": "changelog",
                    "topics": ["软件工程"],
                },
                ensure_ascii=False,
            )

    fake = EvalLLM()
    report = eval_judge(
        dataset,
        model="fake-model",
        magpie_client=fake,
        concurrency=4,
    )

    assert report.total == 4
    assert report.completed == 4
    assert report.accuracy == 0.75
    assert report.labels["keep"].accuracy == 0.5
    assert report.labels["keep"].precision == 1.0
    assert report.labels["keep"].recall == 0.5
    assert report.labels["drop"].accuracy == 1.0
    assert report.labels["drop"].precision == 2 / 3
    assert report.labels["drop"].recall == 1.0
    assert len(report.mismatches) == 1
    mismatch = report.mismatches[0]
    assert mismatch.expected == "keep"
    assert mismatch.predicted == "drop"
    assert mismatch.reason == "营销稿"
    assert mismatch.title == "Keep Product Marketing"
    assert report.errors == ()
    assert all("摘要：" in prompt for prompt in fake.prompts)
    assert all("分类：" in prompt for prompt in fake.prompts)

    markdown_path = write_eval_report(
        report, tmp_path / "report.md"
    )
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "总体准确率：75.0%" in markdown
    assert "Keep Product Marketing" in markdown
    assert "营销稿" in markdown
    json_path = write_eval_report(report, tmp_path / "report.json")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["accuracy"] == 0.75
    assert payload["mismatches"][0]["expected"] == "keep"


def test_parse_rejects_topics_outside_taxonomy() -> None:
    with pytest.raises(JudgeResponseError, match="受控词表"):
        parse_judge_response(
            '{"verdict":"drop","reason":"营销稿",'
            '"topics":["marketing","release"]}',
            input_source="feed",
        )


def test_prompt_locks_canonical_tags() -> None:
    from blog_aggregator.judge import PROMPT_VERSION, SYSTEM_PROMPT
    from blog_aggregator.taxonomy import CANONICAL_TAGS

    assert PROMPT_VERSION == "v4"
    assert "reason_en" in SYSTEM_PROMPT
    assert "禁止自造词" in SYSTEM_PROMPT
    assert "title_zh" in SYSTEM_PROMPT
    assert "title_en" in SYSTEM_PROMPT
    for tag in CANONICAL_TAGS:
        assert tag in SYSTEM_PROMPT


def test_parse_keeps_optional_title_translations() -> None:
    decision = parse_judge_response(
        '{"verdict":"keep","reason":"内核细节充分","topics":["PostgreSQL"],'
        '"title_zh":"  PostgreSQL 的缓冲管理  ","title_en": 12}',
        input_source="feed",
    )
    assert decision.title_zh == "PostgreSQL 的缓冲管理"
    assert decision.title_en is None
    omitted = parse_judge_response(
        '{"verdict":"drop","reason":"发布公告","topics":["软件工程"]}',
        input_source="article",
    )
    assert omitted.title_zh is None
    assert omitted.title_en is None


def test_parse_keeps_optional_english_reason_and_drops_chinese() -> None:
    kept = parse_judge_response(
        '{"verdict":"keep","reason":"缓冲管理讲清楚了","reason_en":"Explains buffer management.",'
        '"topics":["PostgreSQL"]}',
        input_source="feed",
    )
    assert kept.reason_en == "Explains buffer management."
    missing = parse_judge_response(
        '{"verdict":"drop","reason":"发布公告","topics":["软件工程"]}',
        input_source="article",
    )
    assert missing.reason_en is None
    leaked = parse_judge_response(
        '{"verdict":"keep","reason":"内核细节充分","reason_en":"这是中文理由",'
        '"topics":["数据库"]}',
        input_source="feed",
    )
    assert leaked.reason_en is None


def test_existing_verdict_is_not_rejudged_when_prompt_changes(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    source = Source(
        id="legacy",
        name="Legacy",
        kind="feed",
        url="https://legacy.example/feed",
        judge_backfill=True,
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=lambda _source: [
            Entry(
                "Kept",
                "https://legacy.example/kept",
                "2026-12-01T00:00:00Z",
                "Legacy",
            )
        ],
        now=FIRST,
        max_workers=1,
    )
    verdicts_path.write_text(
        json.dumps(
            {
                "url": "https://legacy.example/kept",
                "verdict": "keep",
                "reason": "旧判定",
                "topics": ["自定义旧标签"],
                "model": "old",
                "prompt_version": "v1",
                "input_source": "article",
                "judged_at": FIRST,
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    fake = FakeLLM()
    result = run_judge(
        db_path,
        verdicts_path,
        sources=(source,),
        magpie_client=fake,
        article_fetcher=lambda document: ArticleContent(
            text="正文", input_source="feed"
        ),
    )
    assert result.candidates == 0
    assert result.written == 0
    assert fake.calls == []
    assert result.prompt_version == "v4"
    stored = load_verdicts(verdicts_path)
    assert stored["https://legacy.example/kept"].prompt_version == "v1"
    assert stored["https://legacy.example/kept"].topics == ("自定义旧标签",)


def _completion(content: str, status: int = 200, **kwargs) -> httpx.Response:
    return httpx.Response(
        status,
        json={"choices": [{"message": {"content": content}}]},
        **kwargs,
    )


def test_resolve_judge_config_keeps_local_magpie_defaults(monkeypatch) -> None:
    for name in (
        "JUDGE_API_KEY",
        "JUDGE_BASE_URL",
        "JUDGE_MODEL",
        "JUDGE_CONCURRENCY",
        "JUDGE_MAX_TOKENS",
        "JUDGE_DISABLE_THINKING",
    ):
        monkeypatch.delenv(name, raising=False)

    config = resolve_judge_config()

    assert config.base_url == DEFAULT_BASE_URL
    assert config.model == DEFAULT_MODEL
    assert config.concurrency == DEFAULT_CONCURRENCY
    assert config.api_key is None
    assert config.max_tokens is None
    assert config.disable_thinking is False


def test_resolve_judge_config_prefers_explicit_arguments(monkeypatch) -> None:
    monkeypatch.setenv("JUDGE_MODEL", "from-env")
    monkeypatch.setenv("JUDGE_BASE_URL", "https://env.example/v1")
    monkeypatch.setenv("JUDGE_API_KEY", "sk-env")
    monkeypatch.setenv("JUDGE_DISABLE_THINKING", "1")
    monkeypatch.setenv("JUDGE_MAX_TOKENS", "256")
    monkeypatch.setenv("JUDGE_CONCURRENCY", "8")

    config = resolve_judge_config(
        model="from-cli",
        base_url="https://cli.example/v1",
        api_key="sk-cli",
        max_tokens=128,
        disable_thinking=False,
        concurrency=2,
    )

    assert config.model == "from-cli"
    assert config.base_url == "https://cli.example/v1"
    assert config.api_key == "sk-cli"
    assert config.max_tokens == 128
    assert config.disable_thinking is False
    assert config.concurrency == 2


def test_magpie_default_request_omits_auth_thinking_and_max_tokens() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content.decode())
        seen["auth"] = request.headers.get("Authorization")
        return _completion("ok")

    client = MagpieClient(transport=httpx.MockTransport(handler))
    with client:
        assert client.complete(system_prompt="system", user_prompt="user") == "ok"

    body = seen["body"]
    assert isinstance(body, dict)
    assert "thinking" not in body
    assert "max_tokens" not in body
    assert seen["auth"] is None
    assert repr(client) == (
        "MagpieClient(base_url='http://127.0.0.1:3425/v1', "
        "model='workbuddy/hy4flash', api_key=unset)"
    )


def test_magpie_sends_bearer_disable_thinking_and_max_tokens() -> None:
    secret = "sk-test-secret-value"
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content.decode())
        seen["auth"] = request.headers.get("Authorization")
        return _completion("ok")

    client = MagpieClient(
        api_key=secret,
        disable_thinking=True,
        max_tokens=512,
        transport=httpx.MockTransport(handler),
    )
    with client:
        client.complete(system_prompt="system", user_prompt="user")

    assert seen["auth"] == f"Bearer {secret}"
    assert seen["body"]["thinking"] == {"type": "disabled"}
    assert seen["body"]["max_tokens"] == 512
    assert secret not in repr(client)


def test_magpie_retries_429_using_retry_after() -> None:
    attempts = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return httpx.Response(
                429,
                headers={"Retry-After": "1.5"},
                text="slow down",
            )
        return _completion("ok")

    client = MagpieClient(
        transport=httpx.MockTransport(handler),
        retry_delay=0.2,
        rate_limit_attempts=3,
        sleep=sleeps.append,
    )
    with client:
        assert client.complete(system_prompt="s", user_prompt="u") == "ok"

    assert attempts == 3
    assert sleeps == [1.5, 1.5]


def test_magpie_retries_429_with_exponential_backoff_and_cap() -> None:
    attempts = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, text="later")
        if attempts == 2:
            when = formatdate(1_700_000_000 + 90, usegmt=True)
            return httpx.Response(
                429,
                headers={"Retry-After": when},
                text="later",
            )
        return _completion("ok")

    client = MagpieClient(
        transport=httpx.MockTransport(handler),
        retry_delay=0.5,
        rate_limit_attempts=3,
        max_retry_delay=8,
        now=lambda: 1_700_000_000,
        sleep=sleeps.append,
    )
    with client:
        assert client.complete(system_prompt="s", user_prompt="u") == "ok"

    assert attempts == 3
    assert sleeps == [0.5, 8.0]


def test_magpie_aborts_401_and_402_without_retry_or_leaking_key(
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret = "sk-test-secret-value"
    caplog.set_level(logging.DEBUG, logger="blog_aggregator")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == f"Bearer {secret}"
        status = 401 if request.url.path.endswith("/chat/completions") else 200
        if request.method == "GET":
            return httpx.Response(401, text=f"denied {secret}")
        return httpx.Response(status, text=f"denied {secret}")

    client = MagpieClient(
        base_url="https://api.example.test",
        api_key=secret,
        transport=httpx.MockTransport(handler),
        sleep=lambda delay: (_ for _ in ()).throw(AssertionError(delay)),
    )
    with client, pytest.raises(JudgeCredentialError, match="HTTP 401") as caught:
        client.ensure_available()
    assert secret not in str(caught.value)
    assert "[REDACTED]" in str(caught.value)

    posts = {"n": 0}

    def post_handler(request: httpx.Request) -> httpx.Response:
        posts["n"] += 1
        return httpx.Response(402, text=f"balance {secret}")

    client = MagpieClient(
        api_key=secret,
        transport=httpx.MockTransport(post_handler),
        sleep=lambda delay: (_ for _ in ()).throw(AssertionError(delay)),
    )
    with client, pytest.raises(JudgeCredentialError, match="HTTP 402") as caught:
        client.complete(system_prompt="s", user_prompt="u")
    assert posts["n"] == 1
    assert secret not in str(caught.value)
    assert secret not in caplog.text


def test_execute_judgments_aborts_immediately_on_credential_error() -> None:
    class FatalLLM:
        def __init__(self) -> None:
            self.calls = 0

        def ensure_available(self) -> None:
            return None

        def complete(self, *, system_prompt: str, user_prompt: str) -> str:
            self.calls += 1
            raise JudgeCredentialError(
                "magpie chat/completions HTTP 401: unauthorized"
            )

    documents = [
        JudgeDocument(
            url=f"https://alpha.example/{index}",
            title=f"Article {index}",
            source="Alpha",
        )
        for index in range(4)
    ]
    client = FatalLLM()
    with pytest.raises(JudgeCredentialError, match="HTTP 401"):
        judge_module._execute_judgments(
            documents,
            client=client,
            article_fetcher=lambda document: ArticleContent(
                text="正文",
                input_source="feed",
            ),
            concurrency=1,
            on_success=lambda index, document, decision: None,
        )
    assert client.calls == 1


def test_judge_cli_prefers_flags_and_hides_api_key(
    monkeypatch, capsys
) -> None:
    secret = "sk-test-secret-value"
    monkeypatch.setenv("JUDGE_MODEL", "env-model")
    monkeypatch.setenv("JUDGE_BASE_URL", "https://env.example/v1")
    monkeypatch.setenv("JUDGE_API_KEY", secret)
    monkeypatch.setenv("JUDGE_DISABLE_THINKING", "1")
    monkeypatch.setenv("JUDGE_MAX_TOKENS", "512")
    monkeypatch.setenv("JUDGE_CONCURRENCY", "3")
    captured: dict[str, object] = {}

    def fake_run_judge(*args, **kwargs):
        captured.update(kwargs)
        return JudgeRunResult(
            verdicts_path=Path("verdicts.jsonl"),
            candidates=0,
            written=0,
            errors=(),
            model=kwargs["model"],
            prompt_version="v3",
        )

    monkeypatch.setattr(cli, "run_judge", fake_run_judge)
    code = cli.main(
        [
            "judge",
            "--db",
            "entries.db",
            "--verdicts",
            "verdicts.jsonl",
            "--model",
            "cli-model",
            "--no-disable-thinking",
        ]
    )
    output = capsys.readouterr()
    assert code == 0
    assert captured["model"] == "cli-model"
    assert captured["base_url"] == "https://env.example/v1"
    assert captured["api_key"] == secret
    assert captured["max_tokens"] == 512
    assert captured["concurrency"] == 3
    assert captured["disable_thinking"] is False
    assert secret not in output.out
    assert secret not in output.err


def test_publish_cli_warning_redacts_api_key(monkeypatch, capsys) -> None:
    from blog_aggregator.cli import _emit_judge_warning

    secret = "sk-test-secret-value"
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    _emit_judge_warning(f"upstream said {secret}", secret)
    err = capsys.readouterr().err
    assert secret not in err
    assert "[REDACTED]" in err
    assert "判定告警:" in err
    assert "::warning::" in err
