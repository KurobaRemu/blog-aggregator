import argparse
import json
import sys

from blog_aggregator.aggregate import aggregate
from blog_aggregator.collect import run_collect
from blog_aggregator.models import Entry
from blog_aggregator.site import build_site


def render_result(entries: list[Entry], errors: list[str]) -> int:
    json.dump(
        [entry.as_dict() for entry in entries],
        sys.stdout,
        ensure_ascii=False,
        indent=2,
    )
    sys.stdout.write("\n")
    for error in errors:
        print(f"源失败: {error}", file=sys.stderr)
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="聚合仍可订阅的后端工程博客")
    subparsers = parser.add_subparsers(dest="command")
    collect_parser = subparsers.add_parser(
        "collect", help="抓取所有源并写入 SQLite"
    )
    collect_parser.add_argument("--db", required=True, help="SQLite 数据库路径")
    collect_parser.add_argument(
        "--now",
        metavar="ISO-8601",
        help="记录抓取时间；默认当前 UTC 时间",
    )
    build_parser = subparsers.add_parser(
        "build", help="从 SQLite 生成纯静态站点"
    )
    build_parser.add_argument("--db", required=True, help="SQLite 数据库路径")
    build_parser.add_argument("--out", required=True, help="静态站点输出目录")
    build_parser.add_argument(
        "--verdicts",
        metavar="PATH",
        help="LLM 判定 JSONL；文件不存在时按未判定处理",
    )
    args = parser.parse_args(argv)

    if args.command == "collect":
        try:
            report = run_collect(args.db, now=args.now)
        except ValueError as exc:
            print(f"时间格式无效: {exc}", file=sys.stderr)
            return 2
        summary = {
            "sources": len(report.results),
            "ok": len(report.results) - len(report.failures),
            "failed": len(report.failures),
            "added": report.added_count,
            "fetched": report.fetched_count,
        }
        json.dump(summary, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        for result in report.failures:
            print(
                f"源失败: {result.source.name}: {result.run.error}",
                file=sys.stderr,
            )
        return 1 if report.failures else 0

    if args.command == "build":
        result = build_site(
            args.db,
            args.out,
            verdicts_path=args.verdicts,
        )
        summary = {
            "out": str(result.out_dir),
            "entries": result.home_entries,
            "sources": result.source_pages,
        }
        json.dump(summary, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    entries, errors = aggregate()
    return render_result(entries, errors)
