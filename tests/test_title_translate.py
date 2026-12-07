import json
from pathlib import Path

from blog_aggregator import cli
from blog_aggregator.judge import MagpieUnavailableError
from blog_aggregator.models import Entry
from blog_aggregator.store import Store
from blog_aggregator.title_translate import (
    TitleTranslateError,
    translate_titles,
)

PRESERVE = (
    "verdict",
    "reason",
    "topics",
    "model",
    "prompt_version",
    "input_source",
    "judged_at",
)


class FakeTranslator:
    def __init__(self, *, fail_batches: bool = False) -> None:
        self.calls: list[str] = []
        self.fail_batches = fail_batches

    def ensure_available(self) -> None:
        return None

    def complete(self, *, system_prompt: str, user_prompt: str) -> str:
        self.calls.append(user_prompt)
        payload = json.loads(user_prompt.split("\n", 1)[1])
        if self.fail_batches and len(payload) > 1:
            return "not json at all"
        translated = {}
        for item in payload:
            if item["direction"] == "zh":
                translated[item["id"]] = {"title_zh": f"译：{item['title']}"}
            else:
                translated[item["id"]] = {"title_en": f"EN {item['title']}"}
        return json.dumps(translated, ensure_ascii=False)


class DownTranslator:
    def ensure_available(self) -> None:
        raise MagpieUnavailableError("magpie down")

    def complete(self, *, system_prompt: str, user_prompt: str) -> str:
        raise AssertionError("不应在不可用时请求译文")


def _seed(tmp_path: Path) -> tuple[Path, Path, str]:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    with Store(db_path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "How We Scale PostgreSQL",
                    "https://example.com/en",
                    "2026-12-01T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "数据库内核随笔",
                    "https://example.com/zh",
                    "2026-12-02T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "Already Translated",
                    "https://example.com/done",
                    "2026-12-03T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "Dropped Launch",
                    "https://example.com/drop",
                    "2026-12-04T00:00:00Z",
                    "Alpha",
                ),
            ],
            fetched_at="2026-12-04T00:00:00Z",
        )
    done = {
        "url": "https://example.com/done",
        "verdict": "keep",
        "reason": "已有译文",
        "topics": ["软件工程"],
        "model": "old",
        "prompt_version": "v1",
        "input_source": "feed",
        "judged_at": "2026-12-01T00:00:00Z",
        "title_zh": "已经译好",
        "extra": {"kept": True},
    }
    lines = [
        json.dumps(
            {
                "url": "https://example.com/en",
                "verdict": "keep",
                "reason": "内核",
                "topics": ["PostgreSQL", "数据库"],
                "model": "old",
                "prompt_version": "v1",
                "input_source": "article",
                "judged_at": "2026-12-01T00:00:00Z",
                "extra": {"kept": True},
            },
            ensure_ascii=False,
        ),
        "",
        "not json",
        json.dumps(
            {
                "url": "https://example.com/zh",
                "verdict": "keep",
                "reason": "中文原题",
                "topics": ["数据库"],
                "model": "old",
                "prompt_version": "v2",
                "input_source": "article",
                "judged_at": "2026-12-02T00:00:00Z",
            },
            ensure_ascii=False,
        ),
        json.dumps(done, ensure_ascii=False),
        json.dumps(
            {
                "url": "https://example.com/drop",
                "verdict": "drop",
                "reason": "发布公告",
                "topics": ["软件工程"],
                "model": "old",
                "prompt_version": "v1",
                "input_source": "feed",
                "judged_at": "2026-12-03T00:00:00Z",
            },
            ensure_ascii=False,
        ),
    ]
    original = "\n".join(lines) + "\n"
    verdicts_path.write_text(original, encoding="utf-8")
    return db_path, verdicts_path, original


def _records(path: Path) -> list[dict]:
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            records.append(parsed)
    return records


def test_translate_titles_preserves_existing_fields(tmp_path: Path) -> None:
    db_path, verdicts_path, original = _seed(tmp_path)
    before = {
        record["url"]: {
            key: record.get(key) for key in PRESERVE if key in record
        }
        | {
            key: record[key]
            for key in record
            if key not in {"title_zh", "title_en"}
        }
        for record in _records(verdicts_path)
    }
    before_lines = original.splitlines()
    fake = FakeTranslator(fail_batches=True)
    result = translate_titles(
        verdicts_path,
        db_path,
        client=fake,
        concurrency=2,
        batch_size=8,
    )
    assert result.needed == 2
    assert result.written == 2
    assert result.title_zh == 1
    assert result.title_en == 1
    assert result.errors == ()
    assert fake.calls
    assert all("not json" not in call for call in fake.calls[1:])

    updated_lines = verdicts_path.read_text(encoding="utf-8").splitlines()
    assert len(updated_lines) == len(before_lines)
    assert updated_lines[1] == ""
    assert updated_lines[2] == "not json"
    records = _records(verdicts_path)
    assert [record["url"] for record in records] == [
        item["url"] for item in before.values()
    ]
    by_url = {record["url"]: record for record in records}
    for url, stable in before.items():
        current = {
            key: value
            for key, value in by_url[url].items()
            if key not in {"title_zh", "title_en"}
        }
        assert current == stable
    assert by_url["https://example.com/en"]["title_zh"] == (
        "译：How We Scale PostgreSQL"
    )
    assert "title_en" not in by_url["https://example.com/en"]
    assert by_url["https://example.com/zh"]["title_en"] == "EN 数据库内核随笔"
    assert "title_zh" not in by_url["https://example.com/zh"]
    assert by_url["https://example.com/done"]["title_zh"] == "已经译好"
    assert "title_zh" not in by_url["https://example.com/drop"]
    assert "title_en" not in by_url["https://example.com/drop"]
    assert by_url["https://example.com/en"]["prompt_version"] == "v1"
    assert by_url["https://example.com/zh"]["topics"] == ["数据库"]

    again = FakeTranslator()
    second = translate_titles(verdicts_path, db_path, client=again)
    assert second.needed == 0
    assert second.written == 0
    assert again.calls == []
    assert verdicts_path.read_text(encoding="utf-8").splitlines() == updated_lines


def test_translate_titles_leaves_file_untouched_when_magpie_is_down(
    tmp_path: Path,
) -> None:
    db_path, verdicts_path, original = _seed(tmp_path)
    try:
        translate_titles(verdicts_path, db_path, client=DownTranslator())
    except MagpieUnavailableError as exc:
        assert "down" in str(exc)
    else:
        raise AssertionError("应当在 magpie 不可用时失败")
    assert verdicts_path.read_text(encoding="utf-8") == original


def test_translate_titles_rejects_bad_single_item(tmp_path: Path) -> None:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    with Store(db_path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "A long English engineering essay about buffers",
                    "https://example.com/bad",
                    "2026-12-01T00:00:00Z",
                    "Alpha",
                )
            ],
            fetched_at="2026-12-01T00:00:00Z",
        )
    original = (
        json.dumps(
            {
                "url": "https://example.com/bad",
                "verdict": "keep",
                "reason": "内核",
                "topics": ["数据库"],
                "model": "old",
                "prompt_version": "v2",
                "input_source": "article",
                "judged_at": "2026-12-01T00:00:00Z",
            },
            ensure_ascii=False,
        )
        + "\n"
    )
    verdicts_path.write_text(original, encoding="utf-8")

    class Echo:
        def ensure_available(self) -> None:
            return None

        def complete(self, *, system_prompt: str, user_prompt: str) -> str:
            return '{"0": {"title_zh": "still english only"}}'

    result = translate_titles(
        verdicts_path,
        db_path,
        client=Echo(),
        batch_size=1,
    )
    assert result.written == 0
    assert result.errors
    assert verdicts_path.read_text(encoding="utf-8") == original


def test_cli_translate_titles_missing_file_exits_2(tmp_path: Path) -> None:
    code = cli.main(
        [
            "translate-titles",
            "--verdicts",
            str(tmp_path / "missing.jsonl"),
            "--db",
            str(tmp_path / "missing.db"),
        ]
    )
    assert code == 2


def test_translate_titles_rejects_bad_arguments(tmp_path: Path) -> None:
    try:
        translate_titles(
            tmp_path / "missing.jsonl",
            tmp_path / "missing.db",
            concurrency=0,
        )
    except TitleTranslateError:
        return
    raise AssertionError("concurrency=0 应当失败")
