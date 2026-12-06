import json
from pathlib import Path

import pytest

from blog_aggregator import cli
from blog_aggregator.judge import MagpieUnavailableError
from blog_aggregator.models import Entry
from blog_aggregator.store import Store
from blog_aggregator.tag_cleanup import (
    TagCleanupError,
    TagCleanupResult,
    clean_verdict_tags,
)
from blog_aggregator.taxonomy import CANONICAL_TAG_SET

FIRST = "2026-12-06T00:00:00Z"


class FakeCleanupLLM:
    def __init__(
        self,
        mapping: dict[str, str | None] | None = None,
        *,
        backfill: str | None = "软件工程",
        unavailable: bool = False,
    ) -> None:
        self.mapping = mapping or {}
        self.backfill = backfill
        self.unavailable = unavailable
        self.map_batches: list[list[str]] = []
        self.backfill_batches: list[list[dict]] = []

    def ensure_available(self) -> None:
        if self.unavailable:
            raise MagpieUnavailableError("magpie down")

    def complete(self, *, system_prompt: str, user_prompt: str) -> str:
        if user_prompt.startswith("映射以下旧标签"):
            tags = json.loads(user_prompt.split("\n", 1)[1])
            self.map_batches.append(tags)
            return json.dumps(
                {tag: self.mapping.get(tag) for tag in tags},
                ensure_ascii=False,
            )
        if user_prompt.startswith("为以下文章补打标签"):
            items = json.loads(user_prompt.split("\n", 1)[1])
            self.backfill_batches.append(items)
            topics = [] if self.backfill is None else [self.backfill]
            return json.dumps(
                [{"url": item["url"], "topics": topics} for item in items],
                ensure_ascii=False,
            )
        raise AssertionError(user_prompt[:80])


def _write_verdicts(path: Path, records: list[dict], prefix: str = "") -> None:
    body = "".join(
        json.dumps(record, ensure_ascii=False) + "\n" for record in records
    )
    path.write_text(prefix + body, encoding="utf-8")


def _seed_db(path: Path) -> None:
    with Store(path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "支付对账的幂等设计",
                    "https://example.com/pay",
                    "2026-12-01T00:00:00Z",
                    "Alpha",
                    summary="<p>扣款、对账和重试。</p>",
                )
            ],
            fetched_at=FIRST,
        )


def test_clean_tags_rewrites_only_topics_and_backfills_empty_keeps(
    tmp_path: Path,
) -> None:
    verdicts = tmp_path / "verdicts.jsonl"
    database = tmp_path / "entries.db"
    _seed_db(database)
    canonical = {
        "url": "https://example.com/canon",
        "verdict": "keep",
        "reason": "已经是标准标签",
        "topics": ["PostgreSQL"],
        "model": "old-model",
        "prompt_version": "v1",
        "input_source": "article",
        "judged_at": FIRST,
    }
    aliased = {
        "url": "https://example.com/alias",
        "verdict": "keep",
        "reason": "别名与未知词",
        "topics": ["postgres", "调试", "nope", "rails", "k8s"],
        "model": "old-model",
        "prompt_version": "v1",
        "extra": {"kept": True},
    }
    needs_llm = {
        "url": "https://example.com/llm",
        "verdict": "keep",
        "reason": "专有产品",
        "topics": ["WeirdSDK"],
        "prompt_version": "v1",
    }
    needs_backfill = {
        "url": "https://example.com/pay",
        "verdict": "keep",
        "reason": "支付链路有工程细节",
        "topics": ["Payments"],
        "prompt_version": "v1",
    }
    dropped = {
        "url": "https://example.com/drop",
        "decision": "drop",
        "reason": "发布公告",
        "topics": ["Payments"],
        "prompt_version": "v1",
    }
    _write_verdicts(
        verdicts,
        [canonical, aliased, needs_llm, needs_backfill, dropped],
        prefix="\nnot json\n",
    )
    original_canonical = json.dumps(canonical, ensure_ascii=False)
    fake = FakeCleanupLLM({"WeirdSDK": "NOT_A_TAG", "Payments": None})

    result = clean_verdict_tags(
        verdicts,
        database,
        client=fake,
        map_attempts=0,
        backfill_attempts=0,
        clock=lambda: FIRST,
    )

    text = verdicts.read_text(encoding="utf-8")
    assert text.startswith("\nnot json\n")
    lines = [line for line in text.splitlines() if line.startswith("{")]
    records = [json.loads(line) for line in lines]
    assert [record["url"] for record in records] == [
        canonical["url"],
        aliased["url"],
        needs_llm["url"],
        needs_backfill["url"],
        dropped["url"],
    ]
    assert lines[0] == original_canonical
    assert records[1]["topics"] == ["PostgreSQL", "调试", "Ruby"]
    assert records[1]["reason"] == "别名与未知词"
    assert records[1]["extra"] == {"kept": True}
    assert records[1]["prompt_version"] == "v1"
    assert records[2]["topics"] == ["软件工程"]
    assert records[2]["reason"] == "专有产品"
    assert records[3]["topics"] == ["软件工程"]
    assert records[4]["decision"] == "drop"
    assert records[4]["topics"] == []
    assert records[4]["reason"] == "发布公告"
    assert {topic for record in records for topic in record["topics"]} <= (
        CANONICAL_TAG_SET
    )
    assert result.lines == 7
    assert result.keep == 4
    assert result.drop == 1
    assert result.llm_null_tags == 3
    assert result.backfilled_keeps == 2
    assert result.out_of_vocab == 0
    assert result.empty_keeps == 0
    assert result.unique_after <= 58
    assert fake.map_batches
    assert {item["url"] for batch in fake.backfill_batches for item in batch} == {
        "https://example.com/llm",
        "https://example.com/pay",
    }
    pay_item = next(
        item
        for batch in fake.backfill_batches
        for item in batch
        if item["url"] == "https://example.com/pay"
    )
    assert "支付对账" in pay_item["title"]
    assert "扣款" in pay_item["summary"]
    mapping = json.loads(result.mapping_path.read_text(encoding="utf-8"))
    assert mapping["mappings"]["postgres"]["to"] == "PostgreSQL"
    assert mapping["mappings"]["Payments"]["to"] is None
    assert mapping["mappings"]["Payments"]["via"] == "llm"
    assert len(mapping["backfill"]) == 2

    before_second = verdicts.read_bytes()
    second = clean_verdict_tags(
        verdicts,
        database,
        client=FakeCleanupLLM(unavailable=True),
        map_attempts=0,
        backfill_attempts=0,
        clock=lambda: FIRST,
    )
    assert verdicts.read_bytes() == before_second
    assert second.llm_mapped_tags == 0
    assert second.llm_null_tags == 0
    assert second.backfilled_keeps == 0
    assert second.unique_after == result.unique_after


def test_clean_tags_keeps_file_when_magpie_is_unavailable(tmp_path: Path) -> None:
    verdicts = tmp_path / "verdicts.jsonl"
    _write_verdicts(
        verdicts,
        [
            {
                "url": "https://example.com/a",
                "verdict": "keep",
                "reason": "细节",
                "topics": ["UnknownTag"],
            }
        ],
    )
    original = verdicts.read_bytes()
    with pytest.raises(MagpieUnavailableError):
        clean_verdict_tags(
            verdicts,
            tmp_path / "entries.db",
            client=FakeCleanupLLM(unavailable=True),
            map_attempts=0,
            backfill_attempts=0,
        )
    assert verdicts.read_bytes() == original
    assert not (tmp_path / "tag-mapping.json").exists()


def test_clean_tags_keeps_file_when_backfill_fails(tmp_path: Path) -> None:
    verdicts = tmp_path / "verdicts.jsonl"
    database = tmp_path / "entries.db"
    _seed_db(database)
    _write_verdicts(
        verdicts,
        [
            {
                "url": "https://example.com/pay",
                "verdict": "keep",
                "reason": "支付链路",
                "topics": ["Payments"],
                "prompt_version": "v1",
            }
        ],
    )
    original = verdicts.read_bytes()
    with pytest.raises(TagCleanupError):
        clean_verdict_tags(
            verdicts,
            database,
            client=FakeCleanupLLM({"Payments": None}, backfill=None),
            map_attempts=0,
            backfill_attempts=0,
        )
    assert verdicts.read_bytes() == original


def test_clean_tags_batches_unmatched_labels(tmp_path: Path) -> None:
    verdicts = tmp_path / "verdicts.jsonl"
    database = tmp_path / "entries.db"
    Store(database).close()
    tags = [f"Unknown{index}" for index in range(100)]
    _write_verdicts(
        verdicts,
        [
            {
                "url": "https://example.com/only",
                "verdict": "drop",
                "reason": "噪声",
                "topics": tags,
            }
        ],
    )
    fake = FakeCleanupLLM({tag: "软件工程" for tag in tags})
    result = clean_verdict_tags(
        verdicts,
        database,
        client=fake,
        batch_size=80,
        concurrency=2,
        map_attempts=0,
        backfill_attempts=0,
    )
    assert sorted(len(batch) for batch in fake.map_batches) == [20, 80]
    assert sum(len(batch) for batch in fake.map_batches) == 100
    record = json.loads(
        [line for line in verdicts.read_text(encoding="utf-8").splitlines() if line][0]
    )
    assert record["topics"] == ["软件工程"]
    assert record["reason"] == "噪声"
    assert result.deterministic_tags == 0
    assert result.llm_mapped_tags == 100
    assert result.backfilled_keeps == 0


def test_clean_tags_cli_prints_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    verdicts = tmp_path / "verdicts.jsonl"
    database = tmp_path / "entries.db"
    verdicts.write_text("{}\n", encoding="utf-8")
    database.write_text("", encoding="utf-8")

    def fake_clean(*_args, **_kwargs) -> TagCleanupResult:
        return TagCleanupResult(
            verdicts_path=verdicts,
            mapping_path=tmp_path / "tag-mapping.json",
            lines=1,
            urls=1,
            keep=1,
            drop=0,
            unique_before=3,
            unique_after=1,
            deterministic_tags=1,
            llm_mapped_tags=1,
            llm_null_tags=1,
            backfilled_keeps=0,
            out_of_vocab=0,
            empty_keeps=0,
        )

    monkeypatch.setattr(cli, "clean_verdict_tags", fake_clean)
    assert cli.main(
        ["clean-tags", "--verdicts", str(verdicts), "--db", str(database)]
    ) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["unique_before"] == 3
    assert payload["unique_after"] == 1

    with pytest.raises(SystemExit) as exc:
        cli.main(
            [
                "clean-tags",
                "--verdicts",
                str(verdicts),
                "--db",
                str(database),
                "--batch-size",
                "10",
            ]
        )
    assert exc.value.code == 2
