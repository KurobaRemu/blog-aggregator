import argparse
import json
import os
import sys
from pathlib import Path

from blog_aggregator.aggregate import aggregate
from blog_aggregator.backfill import (
    BackfillError,
    backfill_urls,
    default_curated_path,
)
from blog_aggregator.catalog import (
    SOURCES,
    Source,
    SourceCatalogError,
    default_sources_path,
    load_sources,
)
from blog_aggregator.collect import MAX_WORKERS, run_collect
from blog_aggregator.history import backfill_history, parse_source_ids
from blog_aggregator.judge import (
    DEFAULT_BASE_URL,
    DEFAULT_CONCURRENCY,
    DEFAULT_MODEL,
    EvalDatasetError,
    JudgeError,
    MagpieUnavailableError,
    env_flag,
    env_positive,
    env_text,
    eval_judge,
    redact_secret,
    run_judge,
    run_judge_data_branch,
    write_eval_report,
)
from blog_aggregator.models import Entry
from blog_aggregator.publish import PublishError, run_publish
from blog_aggregator.site import build_site
from blog_aggregator.site_export import export_site
from blog_aggregator.source_import import OpmlImportError, import_opml
from blog_aggregator.tag_cleanup import TagCleanupError, clean_verdict_tags
from blog_aggregator.title_translate import (
    TitleTranslateError,
    translate_titles,
)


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


def _batch_size(value: str) -> int:
    parsed = _positive_count(value)
    if parsed < 80 or parsed > 100:
        raise argparse.ArgumentTypeError("必须在 80 到 100 之间")
    return parsed


def _positive_minutes(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("必须是数字") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("必须大于 0")
    return parsed


def _add_judge_budget_options(parser: argparse.ArgumentParser) -> None:
    """单轮评审的条数上限和时间预算。不传则一次判完当前队列。"""
    parser.add_argument(
        "--judge-limit",
        type=_positive_count,
        default=None,
        metavar="N",
        help="本轮最多判定 N 条，按发布时间从新到旧截取；其余留到下轮",
    )
    parser.add_argument(
        "--judge-max-minutes",
        type=_positive_minutes,
        default=None,
        metavar="MINUTES",
        help="本轮判定时间预算。到点后不再派发，在途请求收尾后正常返回",
    )


def _positive_count(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("必须是整数") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("必须大于 0")
    return parsed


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


def _add_judge_client_options(parser: argparse.ArgumentParser) -> None:
    """判定客户端参数：命令行优先，环境变量兜底，默认仍是本机 magpie。"""
    parser.add_argument(
        "--model",
        default=env_text("JUDGE_MODEL") or DEFAULT_MODEL,
        help=f"模型；环境变量 JUDGE_MODEL，默认 {DEFAULT_MODEL}",
    )
    parser.add_argument(
        "--base-url",
        default=env_text("JUDGE_BASE_URL") or DEFAULT_BASE_URL,
        metavar="URL",
        help=(
            "OpenAI 兼容端点；环境变量 JUDGE_BASE_URL，"
            f"默认 {DEFAULT_BASE_URL}"
        ),
    )
    parser.add_argument(
        "--concurrency",
        type=_positive_count,
        default=env_positive("JUDGE_CONCURRENCY") or DEFAULT_CONCURRENCY,
        metavar="N",
        help=(
            "并发判定数；环境变量 JUDGE_CONCURRENCY，"
            f"默认 {DEFAULT_CONCURRENCY}"
        ),
    )
    parser.add_argument(
        "--api-key",
        default=env_text("JUDGE_API_KEY"),
        help="可选 Bearer token；优先用环境变量 JUDGE_API_KEY，不会写入日志",
    )
    parser.add_argument(
        "--max-tokens",
        type=_positive_count,
        default=env_positive("JUDGE_MAX_TOKENS"),
        metavar="N",
        help="可选生成上限；环境变量 JUDGE_MAX_TOKENS。未设置时不传该字段",
    )
    parser.add_argument(
        "--disable-thinking",
        action=argparse.BooleanOptionalAction,
        default=env_flag("JUDGE_DISABLE_THINKING"),
        help=(
            "关闭服务端思考；环境变量 JUDGE_DISABLE_THINKING=1。"
            "默认不传该字段"
        ),
    )


def _safe_detail(exc: BaseException, secret: str | None) -> str:
    return redact_secret(str(exc), secret)


def _emit_judge_warning(message: str, secret: str | None = None) -> None:
    text = redact_secret(" ".join(message.split()), secret)
    print(f"判定告警: {text}", file=sys.stderr)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning::{text}", file=sys.stderr)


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
    build_parser.add_argument(
        "--site-origin",
        default=None,
        metavar="URL",
        help="订阅流绝对地址的站点根；默认 https://blog-aggregator.pages.dev",
    )
    _add_catalog_options(build_parser)

    export_parser = subparsers.add_parser(
        "export-site",
        help="导出 Astro contract v1，不写 HTML、不推送",
    )
    export_parser.add_argument("--db", required=True, help="SQLite 数据库路径")
    export_parser.add_argument(
        "--out",
        required=True,
        help="contract v1 目录，例如 web/.generated",
    )
    export_parser.add_argument(
        "--verdicts",
        metavar="PATH",
        help="LLM 判定 JSONL；文件不存在时按未判定处理",
    )
    export_parser.add_argument(
        "--preview-dir",
        metavar="PATH",
        help="额外写入 data/entries.json 与 icons/，供 astro dev 预览",
    )
    export_parser.add_argument(
        "--site-origin",
        default=None,
        metavar="URL",
        help="订阅流绝对地址的站点根；默认 https://blog-aggregator.pages.dev",
    )
    export_parser.add_argument(
        "--now",
        metavar="ISO-8601",
        help="新鲜度计算的当前时间；默认当前 UTC",
    )
    _add_catalog_options(export_parser)

    publish_parser = subparsers.add_parser(
        "publish",
        help="同步 data 分支、构建静态站点，可选推送 site 分支",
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
        "--site-dir",
        metavar="PATH",
        help="检出 site 分支并发布静态站点的独立 worktree 目录",
    )
    publish_parser.add_argument(
        "--site-branch",
        default="site",
        metavar="NAME",
        help="静态站点分支名称；指定 --site-dir 时默认 site",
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
    publish_parser.add_argument(
        "--judge",
        action=argparse.BooleanOptionalAction,
        default=None,
        help=(
            "抓取并提交 entries.db 之后、构建站点之前做增量判定。"
            "省略时仅在 JUDGE_API_KEY 有值时启用"
        ),
    )
    publish_parser.add_argument(
        "--site-origin",
        default=None,
        metavar="URL",
        help="订阅流绝对地址的站点根；默认 https://blog-aggregator.pages.dev",
    )
    _add_judge_client_options(publish_parser)
    _add_judge_budget_options(publish_parser)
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

    judge_parser = subparsers.add_parser(
        "judge",
        help="增量判定未处理条目并回写 verdicts.jsonl",
    )
    judge_parser.add_argument(
        "--db",
        metavar="PATH",
        help="本地模式：SQLite 数据库路径",
    )
    judge_parser.add_argument(
        "--verdicts",
        metavar="PATH",
        help="本地模式：verdicts.jsonl 路径",
    )
    judge_parser.add_argument(
        "--repo",
        metavar="PATH",
        help="data 分支模式：主仓库工作树",
    )
    judge_parser.add_argument(
        "--data-dir",
        metavar="PATH",
        help="data 分支模式：检出 data 分支的独立 worktree",
    )
    judge_parser.add_argument(
        "--push",
        action="store_true",
        help="data 分支模式：提交 verdicts.jsonl 并推送",
    )
    judge_parser.add_argument(
        "--remote",
        default="origin",
        metavar="NAME",
        help="data 分支模式的远端名称；默认 origin",
    )
    judge_parser.add_argument(
        "--branch",
        default="data",
        metavar="NAME",
        help="data 分支模式的分支名称；默认 data",
    )
    _add_judge_client_options(judge_parser)
    _add_judge_budget_options(judge_parser)
    _add_catalog_options(judge_parser)

    eval_parser = subparsers.add_parser(
        "eval-judge",
        help="用带标签的 JSONL 评测集测量当前 prompt 准确率",
    )
    eval_parser.add_argument(
        "--dataset",
        required=True,
        metavar="PATH",
        help="带 label 的评测集 JSONL",
    )
    _add_judge_client_options(eval_parser)
    eval_parser.add_argument(
        "--limit",
        type=_positive_count,
        metavar="N",
        help="只评测前 N 条",
    )
    eval_parser.add_argument(
        "--fetch-article",
        action="store_true",
        help="额外抓取原文；默认只用 title + summary + categories",
    )
    eval_parser.add_argument(
        "--out-report",
        metavar="PATH",
        help="报告路径；.json 为 JSON，其余后缀为 Markdown",
    )

    clean_parser = subparsers.add_parser(
        "clean-tags",
        help="把 verdicts.jsonl 的 topics 收口到受控标签词表",
    )
    clean_parser.add_argument(
        "--verdicts",
        required=True,
        metavar="PATH",
        help="要清洗的 verdicts.jsonl",
    )
    clean_parser.add_argument(
        "--db",
        required=True,
        metavar="PATH",
        help="entries.db，用于空标签 keep 的标题和摘要补打",
    )
    clean_parser.add_argument(
        "--mapping",
        metavar="PATH",
        help="映射表输出路径；默认为 verdicts 同目录的 tag-mapping.json",
    )
    clean_parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"magpie 模型；默认 {DEFAULT_MODEL}",
    )
    clean_parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        metavar="URL",
        help=f"OpenAI 兼容端点；默认 {DEFAULT_BASE_URL}",
    )
    clean_parser.add_argument(
        "--concurrency",
        type=_positive_count,
        default=4,
        metavar="N",
        help="并发请求数；默认 4",
    )
    clean_parser.add_argument(
        "--batch-size",
        type=_batch_size,
        default=80,
        metavar="N",
        help="每批送入模型的旧标签数（80–100，默认 80）",
    )

    translate_parser = subparsers.add_parser(
        "translate-titles",
        help="为 keep 条目补齐 title_zh / title_en，不改动既有判定字段",
    )
    translate_parser.add_argument(
        "--verdicts",
        required=True,
        metavar="PATH",
        help="要回写的 verdicts.jsonl",
    )
    translate_parser.add_argument(
        "--db",
        required=True,
        metavar="PATH",
        help="entries.db，用于读取原题",
    )
    translate_parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"magpie 模型；默认 {DEFAULT_MODEL}",
    )
    translate_parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        metavar="URL",
        help=f"OpenAI 兼容端点；默认 {DEFAULT_BASE_URL}",
    )
    translate_parser.add_argument(
        "--concurrency",
        type=_positive_count,
        default=8,
        metavar="N",
        help="并发请求数；默认 8",
    )
    translate_parser.add_argument(
        "--batch-size",
        type=_positive_count,
        default=16,
        metavar="N",
        help="每批送入模型的标题数；默认 16",
    )

    urls_parser = subparsers.add_parser(
        "backfill-urls",
        help="按 curated.toml 把精选历史文章写入数据库",
    )
    urls_parser.add_argument(
        "--manifest",
        default=str(default_curated_path()),
        help="精选清单路径；默认仓库根 curated.toml",
    )
    urls_parser.add_argument("--db", required=True, help="SQLite 数据库路径")
    urls_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只解析并统计，不写数据库",
    )
    urls_parser.add_argument(
        "--catalog",
        help="源 TOML 路径；默认 sources.toml",
    )
    urls_parser.add_argument(
        "--concurrency",
        type=_positive_count,
        default=6,
        help="抓取并发；默认 6",
    )

    history_parser = subparsers.add_parser(
        "backfill-history",
        help="按源从 feed、sitemap 或归档页回填历史文章",
    )
    history_parser.add_argument("--db", required=True, help="SQLite 数据库路径")
    history_parser.add_argument(
        "--sources",
        action="append",
        default=None,
        help="只回填这些 source id，可重复或用逗号分隔；默认全部历史源",
    )
    history_parser.add_argument(
        "--since-year",
        type=int,
        default=2022,
        help="只保留这个年份及之后的文章；默认 2022",
    )
    history_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只解析并统计，不写数据库",
    )
    history_parser.add_argument(
        "--catalog",
        help="源 TOML 路径；默认 sources.toml",
    )
    history_parser.add_argument(
        "--concurrency",
        type=_positive_count,
        default=6,
        help="抓取并发；默认 6",
    )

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
        try:
            result = build_site(
                args.db,
                args.out,
                site_origin=args.site_origin,
                **build_options,
            )
        except ValueError as exc:
            text = str(exc)
            label = "站点地址无效" if "origin" in text else "构建失败"
            print(f"{label}: {text}", file=sys.stderr)
            return 2
        summary = {
            "out": str(result.out_dir),
            "entries": result.home_entries,
            "sources": result.source_pages,
        }
        json.dump(summary, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    if args.command == "export-site":
        export_options: dict = {
            "verdicts_path": args.verdicts,
            "now": args.now,
            "site_origin": args.site_origin,
            "preview_dir": args.preview_dir,
        }
        if hasattr(args, "sources"):
            try:
                export_options["sources"] = _configured_sources(args)
            except SourceCatalogError as exc:
                print(f"源配置无效: {exc}", file=sys.stderr)
                return 2
        try:
            result = export_site(args.db, args.out, **export_options)
        except ValueError as exc:
            print(f"导出参数无效: {exc}", file=sys.stderr)
            return 2
        summary = {
            "out": str(result.out_dir),
            "entries": result.visible_count,
            "sources": result.source_count,
            "preview": None if result.preview_dir is None else str(result.preview_dir),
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
                site_dir=args.site_dir,
                site_branch=args.site_branch,
                now=args.now,
                max_workers=getattr(args, "max_workers", 16),
                judge=args.judge,
                judge_base_url=args.base_url,
                judge_model=args.model,
                judge_concurrency=args.concurrency,
                judge_api_key=args.api_key,
                judge_max_tokens=args.max_tokens,
                judge_disable_thinking=args.disable_thinking,
                judge_limit=args.judge_limit,
                judge_max_minutes=args.judge_max_minutes,
                site_origin=args.site_origin,
            )
        except (PublishError, ValueError) as exc:
            print(
                f"发布失败: {_safe_detail(exc, args.api_key)}",
                file=sys.stderr,
            )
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
            "site_branch": result.site_branch,
            "site_commit": result.site_commit,
            "site_branch_created": result.site_branch_created,
            "home_entries": result.build.home_entries,
            "source_pages": result.build.source_pages,
            "judge_attempted": result.judge_attempted,
            "judge_written": result.judge_written,
            "judge_errors": result.judge_errors,
            "judge_deferred": result.judge_deferred,
            "judge_warning": redact_secret(
                result.judge_warning or "", args.api_key
            )
            or None,
            "verdicts_commit": result.verdicts_commit,
        }
        json.dump(summary, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        if result.judge_warning:
            _emit_judge_warning(result.judge_warning, args.api_key)
        return 0

    if args.command == "judge":
        local_mode = args.db is not None or args.verdicts is not None
        data_mode = args.repo is not None or args.data_dir is not None
        if local_mode and data_mode:
            print(
                "判定参数无效: 本地模式不能同时使用 --repo/--data-dir",
                file=sys.stderr,
            )
            return 2
        if local_mode:
            if args.db is None or args.verdicts is None:
                print(
                    "判定参数无效: 本地模式需要同时提供 --db 和 --verdicts",
                    file=sys.stderr,
                )
                return 2
            if args.push:
                print(
                    "判定参数无效: --push 只能用于 data 分支模式",
                    file=sys.stderr,
                )
                return 2
        elif args.repo is None or args.data_dir is None:
            print(
                "判定参数无效: 需要 --db + --verdicts，"
                "或 --repo + --data-dir",
                file=sys.stderr,
            )
            return 2

        try:
            sources = _configured_sources(args)
        except SourceCatalogError as exc:
            print(f"源配置无效: {exc}", file=sys.stderr)
            return 2

        try:
            if local_mode:
                result = run_judge(
                    args.db,
                    args.verdicts,
                    sources=sources,
                    base_url=args.base_url,
                    model=args.model,
                    concurrency=args.concurrency,
                    api_key=args.api_key,
                    max_tokens=args.max_tokens,
                    disable_thinking=args.disable_thinking,
                    limit=args.judge_limit,
                    max_minutes=args.judge_max_minutes,
                )
                payload = {
                    "mode": "local",
                    "candidates": result.candidates,
                    "written": result.written,
                    "errors": len(result.errors),
                    "remaining": result.remaining,
                    "deferred": result.deferred,
                    "model": result.model,
                    "prompt_version": result.prompt_version,
                    "verdicts": str(result.verdicts_path),
                }
                error_messages = result.errors
            else:
                data_result = run_judge_data_branch(
                    repo=args.repo,
                    data_dir=args.data_dir,
                    sources=sources,
                    remote=args.remote,
                    branch=args.branch,
                    push=args.push,
                    base_url=args.base_url,
                    model=args.model,
                    concurrency=args.concurrency,
                    api_key=args.api_key,
                    max_tokens=args.max_tokens,
                    disable_thinking=args.disable_thinking,
                    limit=args.judge_limit,
                    max_minutes=args.judge_max_minutes,
                )
                result = data_result.judge
                payload = {
                    "mode": "data",
                    "candidates": result.candidates,
                    "written": result.written,
                    "errors": len(result.errors),
                    "remaining": result.remaining,
                    "deferred": result.deferred,
                    "model": result.model,
                    "prompt_version": result.prompt_version,
                    "verdicts": str(result.verdicts_path),
                    "pushed": data_result.pushed,
                    "data_commit": data_result.data_commit,
                }
                error_messages = result.errors
        except MagpieUnavailableError as exc:
            print(
                "magpie 不可用，未提交或推送判定: "
                f"{_safe_detail(exc, args.api_key)}",
                file=sys.stderr,
            )
            return 2
        except (JudgeError, PublishError, OSError) as exc:
            print(
                f"判定失败: {_safe_detail(exc, args.api_key)}",
                file=sys.stderr,
            )
            return 2

        json.dump(payload, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        for error in error_messages:
            print(
                f"判定失败: {redact_secret(error, args.api_key)}",
                file=sys.stderr,
            )
        return 1 if error_messages else 0

    if args.command == "eval-judge":
        try:
            report = eval_judge(
                args.dataset,
                model=args.model,
                base_url=args.base_url,
                concurrency=args.concurrency,
                limit=args.limit,
                fetch_article=args.fetch_article,
                api_key=args.api_key,
                max_tokens=args.max_tokens,
                disable_thinking=args.disable_thinking,
            )
            if args.out_report:
                write_eval_report(report, args.out_report)
        except MagpieUnavailableError as exc:
            print(
                "magpie 不可用，评测未执行: "
                f"{_safe_detail(exc, args.api_key)}",
                file=sys.stderr,
            )
            return 2
        except (EvalDatasetError, JudgeError, OSError) as exc:
            print(
                f"评测失败: {_safe_detail(exc, args.api_key)}",
                file=sys.stderr,
            )
            return 2

        payload = report.as_dict()
        if args.out_report:
            payload["report"] = str(Path(args.out_report).expanduser())
        json.dump(payload, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        for error in report.errors:
            print(
                f"评测错误: {redact_secret(error, args.api_key)}",
                file=sys.stderr,
            )
        return 1 if report.errors else 0

    if args.command == "clean-tags":
        try:
            result = clean_verdict_tags(
                args.verdicts,
                args.db,
                mapping_path=args.mapping,
                base_url=args.base_url,
                model=args.model,
                concurrency=args.concurrency,
                batch_size=args.batch_size,
            )
        except MagpieUnavailableError as exc:
            print(
                f"magpie 不可用，未改写判定: {exc}",
                file=sys.stderr,
            )
            return 2
        except (TagCleanupError, OSError) as exc:
            print(f"标签清洗失败: {exc}", file=sys.stderr)
            return 2
        json.dump(result.as_dict(), sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    if args.command == "translate-titles":
        try:
            translated = translate_titles(
                args.verdicts,
                args.db,
                base_url=args.base_url,
                model=args.model,
                concurrency=args.concurrency,
                batch_size=args.batch_size,
            )
        except MagpieUnavailableError as exc:
            print(
                f"magpie 不可用，标题翻译未完成: {exc}",
                file=sys.stderr,
            )
            return 2
        except (TitleTranslateError, OSError) as exc:
            print(f"标题翻译失败: {exc}", file=sys.stderr)
            return 2
        json.dump(translated.as_dict(), sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        for error in translated.errors:
            print(f"翻译失败: {error}", file=sys.stderr)
        return 1 if translated.errors else 0

    if args.command in {"backfill-urls", "backfill-history"}:
        catalog_path = getattr(args, "catalog", None)
        try:
            sources = (
                load_sources(catalog_path)
                if catalog_path
                else load_sources(default_sources_path())
            )
        except SourceCatalogError as exc:
            print(f"源配置无效: {exc}", file=sys.stderr)
            return 2
        try:
            if args.command == "backfill-urls":
                stats = backfill_urls(
                    db_path=args.db,
                    manifest=args.manifest,
                    sources=sources,
                    dry_run=args.dry_run,
                    concurrency=args.concurrency,
                )
            else:
                stats = backfill_history(
                    db_path=args.db,
                    sources=sources,
                    since_year=args.since_year,
                    source_ids=parse_source_ids(args.sources),
                    dry_run=args.dry_run,
                    concurrency=args.concurrency,
                )
        except (BackfillError, ValueError, OSError) as exc:
            print(f"历史回填失败: {exc}", file=sys.stderr)
            return 2
        json.dump(stats.as_dict(), sys.stdout, ensure_ascii=False)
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


if __name__ == "__main__":
    raise SystemExit(main())
