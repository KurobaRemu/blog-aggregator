import argparse
import json
import sys
from pathlib import Path

from blog_aggregator.aggregate import aggregate
from blog_aggregator.catalog import (
    SOURCES,
    Source,
    SourceCatalogError,
    default_sources_path,
    load_sources,
)
from blog_aggregator.collect import MAX_WORKERS, run_collect
from blog_aggregator.models import Entry
from blog_aggregator.publish import PublishError, run_publish
from blog_aggregator.site import build_site
from blog_aggregator.source_import import OpmlImportError, import_opml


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


def _worker_count(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("必须是整数") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("必须大于 0")
    return min(parsed, MAX_WORKERS)


def _add_catalog_options(
    parser: argparse.ArgumentParser, *, workers: bool = False
) -> None:
    parser.add_argument(
        "--sources",
        metavar="PATH",
        default=argparse.SUPPRESS,
        help=f"源 TOML 路径；默认 {default_sources_path()}",
    )
    if workers:
        parser.add_argument(
            "--max-workers",
            type=_worker_count,
            default=argparse.SUPPRESS,
            metavar="N",
            help=f"并发上限（1-{MAX_WORKERS}，默认 16）",
        )


def _configured_sources(args: argparse.Namespace) -> tuple[Source, ...]:
    path = getattr(args, "sources", None)
    return load_sources(path) if path else SOURCES


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="聚合仍可订阅的后端工程博客")
    _add_catalog_options(parser, workers=True)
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
    _add_catalog_options(collect_parser, workers=True)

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
    _add_catalog_options(build_parser)

    publish_parser = subparsers.add_parser(
        "publish",
        help="同步 data 分支、抓取入库、提交推送并构建静态站点",
    )
    publish_parser.add_argument(
        "--repo",
        default=".",
        metavar="PATH",
        help="主仓库工作树；默认当前目录",
    )
    publish_parser.add_argument(
        "--data-dir",
        required=True,
        metavar="PATH",
        help="检出 data 分支的独立 worktree 目录",
    )
    publish_parser.add_argument(
        "--out",
        required=True,
        metavar="PATH",
        help="静态站点输出目录",
    )
    publish_parser.add_argument(
        "--summary",
        metavar="PATH",
        help="追加 Markdown 汇总，通常为 $GITHUB_STEP_SUMMARY",
    )
    publish_parser.add_argument(
        "--remote",
        default="origin",
        metavar="NAME",
        help="远端名称；默认 origin",
    )
    publish_parser.add_argument(
        "--branch",
        default="data",
        metavar="NAME",
        help="数据分支名称；默认 data",
    )
    publish_parser.add_argument(
        "--now",
        metavar="ISO-8601",
        help="记录抓取时间；默认当前 UTC 时间",
    )
    _add_catalog_options(publish_parser, workers=True)

    import_parser = subparsers.add_parser(
        "import-opml", help="探测 OPML 清单并追加可用 feed"
    )
    import_parser.add_argument(
        "opml_source", metavar="SOURCE", help="本地 OPML 路径或 http(s) URL"
    )
    import_parser.add_argument(
        "--report",
        metavar="PATH",
        help="写入完整报告；.json 为 JSON，其余后缀为 Markdown",
    )
    _add_catalog_options(import_parser, workers=True)

    aggregate_parser = subparsers.add_parser(
        "aggregate", help="抓取并输出 JSON 数组（默认命令）"
    )
    _add_catalog_options(aggregate_parser, workers=True)

    args = parser.parse_args(argv)

    if args.command == "import-opml":
        sources_path = Path(
            getattr(args, "sources", None) or default_sources_path()
        ).expanduser()
        try:
            report = import_opml(
                args.opml_source,
                sources_path=sources_path,
                report_path=args.report,
                max_workers=getattr(args, "max_workers", 16),
            )
        except (OpmlImportError, SourceCatalogError, OSError) as exc:
            print(f"导入失败: {exc}", file=sys.stderr)
            return 2
        json.dump(report.summary(), sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    if args.command == "collect":
        collect_options: dict = {"now": args.now}
        if hasattr(args, "sources"):
            try:
                collect_options["sources"] = _configured_sources(args)
            except SourceCatalogError as exc:
                print(f"源配置无效: {exc}", file=sys.stderr)
                return 2
        if hasattr(args, "max_workers"):
            collect_options["max_workers"] = args.max_workers
        try:
            report = run_collect(args.db, **collect_options)
        except SourceCatalogError as exc:
            print(f"源配置无效: {exc}", file=sys.stderr)
            return 2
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
        build_options = {
            "verdicts_path": args.verdicts,
        }
        if hasattr(args, "sources"):
            try:
                build_options["sources"] = _configured_sources(args)
            except SourceCatalogError as exc:
                print(f"源配置无效: {exc}", file=sys.stderr)
                return 2
        result = build_site(
            args.db,
            args.out,
            **build_options,
        )
        summary = {
            "out": str(result.out_dir),
            "entries": result.home_entries,
            "sources": result.source_pages,
        }
        json.dump(summary, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    if args.command == "publish":
        sources_arg = getattr(args, "sources", None)
        try:
            sources = (
                load_sources(sources_arg)
                if sources_arg
                else load_sources(default_sources_path())
            )
        except SourceCatalogError as exc:
            print(f"源配置无效: {exc}", file=sys.stderr)
            return 2
        try:
            result = run_publish(
                repo=args.repo,
                data_dir=args.data_dir,
                out_dir=args.out,
                sources=sources,
                summary_path=args.summary,
                remote=args.remote,
                branch=args.branch,
                now=args.now,
                max_workers=getattr(args, "max_workers", 16),
            )
        except (PublishError, ValueError) as exc:
            print(f"发布失败: {exc}", file=sys.stderr)
            return 2
        summary = {
            "sources": len(result.collect.results),
            "ok": len(result.collect.results) - len(result.collect.failures),
            "failed": len(result.collect.failures),
            "added": result.collect.added_count,
            "fetched": result.collect.fetched_count,
            "collect_exit_code": result.collect_exit_code,
            "data_commit": result.data_commit,
            "data_branch_created": result.data_branch.created,
            "home_entries": result.build.home_entries,
            "source_pages": result.build.source_pages,
        }
        json.dump(summary, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    aggregate_options: dict = {}
    if hasattr(args, "sources"):
        try:
            aggregate_options["sources"] = _configured_sources(args)
        except SourceCatalogError as exc:
            print(f"源配置无效: {exc}", file=sys.stderr)
            return 2
    if hasattr(args, "max_workers"):
        aggregate_options["max_workers"] = args.max_workers
    if aggregate_options:
        entries, errors = aggregate(**aggregate_options)
    else:
        entries, errors = aggregate()
    return render_result(entries, errors)
