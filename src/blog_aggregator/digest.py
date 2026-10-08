"""企业微信群机器人早报。只在发送成功后把 url 记为已读。"""

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import httpx

from blog_aggregator.aggregate import aggregate
from blog_aggregator.catalog import SOURCES
from blog_aggregator.summary import first_sentence

WEBHOOK_ENV = "WECOM_WEBHOOK_URL"
DEFAULT_STATE = Path("state/sent-urls.json")
DIGEST_LIMIT = 8
LOW_SOURCES = {
    "AWS Architecture Blog",
    "AWS Database Blog",
    "Google Cloud Blog",
    "Databricks Blog",
}
TOPIC_TERMS = (
    "数据库",
    "存储",
    "中间件",
    "线上",
    "内核",
    "复制",
    "事务",
    "分片",
    "缓存",
    "消息队列",
    "对象存储",
    "database",
    "storage",
    "middleware",
    "mysql",
    "postgres",
    "postgresql",
    "redis",
    "kafka",
    "flink",
    "cache",
    "replication",
    "shard",
    "spanner",
    "dynamodb",
    "aurora",
    "object store",
)


@dataclass(frozen=True)
class Brief:
    title: str
    url: str
    published_at: str
    source: str
    sentence: str


class _Reverse:
    def __init__(self, value: str) -> None:
        self.value = value

    def __lt__(self, other: "_Reverse") -> bool:
        return self.value > other.value


def load_sent_urls(path: Path) -> set[str]:
    if not path.exists():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(url) for url in data.get("urls") or [] if url}


def save_sent_urls(path: Path, urls: set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"urls": sorted(urls)}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def collect_briefs() -> tuple[list[Brief], list[str]]:
    entries, errors = aggregate()
    briefs: list[Brief] = []
    seen: set[str] = set()
    for entry in entries:
        sentence = first_sentence(entry.blurb, entry.title)
        if not sentence or not entry.title or not entry.url or entry.url in seen:
            continue
        seen.add(entry.url)
        briefs.append(
            Brief(
                title=entry.title,
                url=entry.url,
                published_at=entry.published_at,
                source=entry.source,
                sentence=sentence,
            )
        )
    return briefs, errors


def _topical(brief: Brief) -> bool:
    text = f"{brief.title}\n{brief.sentence}".lower()
    return any(term in text for term in TOPIC_TERMS)


def select_digest(briefs: list[Brief], sent_urls: set[str], limit: int = DIGEST_LIMIT) -> list[Brief]:
    fresh = [brief for brief in briefs if brief.url not in sent_urls and brief.sentence]
    fresh.sort(
        key=lambda brief: (
            brief.source in LOW_SOURCES,
            not _topical(brief),
            brief.published_at == "",
            _Reverse(brief.published_at),
        )
    )
    return fresh[:limit]


def render_markdown(briefs: list[Brief]) -> str:
    blocks = ["**后端早报**"]
    for brief in briefs:
        blocks.append(
            "\n".join(
                (
                    f"**{brief.source}**",
                    f"[{_markdown_label(brief.title)}]({brief.url})",
                    brief.sentence,
                )
            )
        )
    return "\n\n".join(blocks)


def _markdown_label(title: str) -> str:
    return title.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def send_wecom(webhook_url: str, content: str) -> None:
    payload = {"msgtype": "markdown", "markdown": {"content": content}}
    try:
        response = httpx.post(webhook_url, json=payload, timeout=20.0)
    except httpx.HTTPError as exc:
        raise RuntimeError("webhook 网络错误") from exc
    if response.status_code >= 400:
        raise RuntimeError(f"webhook HTTP {response.status_code}")
    try:
        body = response.json()
    except json.JSONDecodeError as exc:
        raise RuntimeError("webhook 响应不是 JSON") from exc
    if body.get("errcode") not in (0, "0"):
        raise RuntimeError(f"webhook errcode {body.get('errcode')}")


MARKDOWN_LIMIT = 4096


def fit_briefs(briefs: list[Brief]) -> list[Brief]:
    """单条放不进企微 markdown 上限就跳过，只保留能发出去的。"""
    chosen: list[Brief] = []
    for brief in briefs:
        trial = chosen + [brief]
        if len(render_markdown(trial).encode("utf-8")) <= MARKDOWN_LIMIT:
            chosen.append(brief)
    return chosen


def run_digest(
    *,
    state_path: Path = DEFAULT_STATE,
    dry_run: bool = False,
    webhook_url: str | None = None,
    sender=send_wecom,
    briefs: list[Brief] | None = None,
    errors: list[str] | None = None,
) -> int:
    if briefs is None:
        briefs, errors = collect_briefs()
    errors = errors or []
    for error in errors:
        print(f"源失败: {error}", file=sys.stderr)
    if len(errors) == len(SOURCES) and briefs is not None and not briefs:
        return 1
    sent_urls = load_sent_urls(state_path)
    selected = fit_briefs(select_digest(briefs, sent_urls))
    if not selected:
        print("没有合格的新文章", file=sys.stderr)
        return 0
    content = render_markdown(selected)
    if dry_run:
        sys.stdout.write(content)
        if not content.endswith("\n"):
            sys.stdout.write("\n")
        return 0
    url = webhook_url if webhook_url is not None else os.environ.get(WEBHOOK_ENV, "")
    if not url:
        print(f"缺少环境变量 {WEBHOOK_ENV}", file=sys.stderr)
        return 1
    try:
        sender(url, content)
    except Exception as exc:
        print(f"早报发送失败: {exc}", file=sys.stderr)
        return 1
    save_sent_urls(state_path, sent_urls | {brief.url for brief in selected})
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成企业微信工作日早报")
    parser.add_argument("--dry-run", action="store_true", help="只把早报打到标准输出，不发送，也不记已读")
    parser.add_argument("--state", default=str(DEFAULT_STATE), help="已成功推送的 url 列表")
    args = parser.parse_args(argv)
    return run_digest(state_path=Path(args.state), dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
