#!/usr/bin/env python3
"""对比 python 与 astro 两次 build_site 的数据面，并检查 astro 阅读页契约。"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HASHED_ASSET_CACHE = "public, max-age=31536000, immutable"
SHARED_FILES = (
    "data/entries.json",
    "llms.txt",
    "robots.txt",
    "sitemap.xml",
    "feed.xml",
    "skill/SKILL.md",
    "digest/fresh.json",
    "daily/latest.md",
    "weekly/latest.md",
)
SHARED_DIRS = ("icons", "feed", "digest", "daily", "weekly", "archive", "skill")
REQUIRED_HTML = (
    "index.html",
    "browse.html",
    "en/index.html",
    "en/browse.html",
    "sources/index.html",
    "en/sources/index.html",
    "subscribe/index.html",
    "en/subscribe/index.html",
)


def _files(root: Path, relative: str) -> set[str]:
    base = root / relative
    if not base.exists():
        return set()
    return {
        path.relative_to(root).as_posix()
        for path in base.rglob("*")
        if path.is_file()
    }


def _html_routes(root: Path) -> set[str]:
    routes: set[str] = set()
    for path in root.rglob("*.html"):
        rel = path.relative_to(root).as_posix()
        if "/_astro/" in f"/{rel}" or rel.startswith("_astro/"):
            continue
        routes.add(rel)
    return routes


def _header_rules(text: str) -> list[tuple[str, str]]:
    if "access-control-allow-origin" in text.lower():
        raise ValueError("_headers 含有 Access-Control-Allow-Origin")
    rules: list[tuple[str, str]] = []
    path: str | None = None
    value: str | None = None

    def flush() -> None:
        nonlocal path, value
        if path is None:
            return
        if value is None:
            raise ValueError(f"_headers 规则缺少 Cache-Control: {path}")
        rules.append((path, value))
        path = None
        value = None

    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if raw[:1] in {" ", "\t"}:
            name, header_value = stripped.split(":", 1)
            if name.strip() == "Content-Type":
                continue
            if name.strip() != "Cache-Control":
                raise ValueError(f"不允许的响应头: {raw}")
            if value is not None:
                raise ValueError(f"同一规则出现多个 Cache-Control: {path}")
            value = header_value.strip()
            continue
        flush()
        if not stripped.startswith("/"):
            raise ValueError(f"规则路径必须以 / 开头: {raw}")
        path = stripped
    flush()
    return rules


def _pattern(pattern: str) -> re.Pattern[str]:
    body = ".*".join(re.escape(part) for part in pattern.split("*"))
    return re.compile(f"^{body}$")


def _matches(rules: list[tuple[str, str]], url: str) -> list[tuple[str, str]]:
    return [
        (pattern, value)
        for pattern, value in rules
        if _pattern(pattern).fullmatch(url)
    ]


def _check_headers(root: Path, errors: list[str]) -> None:
    header_path = root / "_headers"
    if not header_path.is_file():
        errors.append("缺少 _headers")
        return
    text = header_path.read_text(encoding="utf-8")
    try:
        rules = _header_rules(text)
    except ValueError as exc:
        errors.append(str(exc))
        return
    if len(rules) >= 100:
        errors.append(f"_headers 规则数 {len(rules)} 不低于 100")
    if len({path for path, _ in rules}) != len(rules):
        errors.append("_headers 有重复路径")
    if not any(path == "/_astro/*" for path, _ in rules):
        errors.append("缺少 /_astro/* 缓存规则")
    asset = _matches(rules, "/_astro/style.deadbeef.css")
    if asset != [("/_astro/*", HASHED_ASSET_CACHE)]:
        errors.append(f"/_astro/* 缓存不正确: {asset}")
    probed = {
        "/",
        "/index.html",
        "/browse",
        "/browse.html",
        "/en/",
        "/en/index.html",
        "/sources/",
        "/sources/index.html",
        "/subscribe/",
        "/en/subscribe/",
        "/data/entries.json",
        "/feed.xml",
        "/llms.txt",
        "/icons/example.png",
        "/_astro/client.js",
    }
    for path in root.rglob("*"):
        if not path.is_file() or path.name == "_headers":
            continue
        probed.add("/" + path.relative_to(root).as_posix())
    for url in sorted(probed):
        matched = _matches(rules, url)
        if len(matched) > 1:
            errors.append(f"{url} 命中 {len(matched)} 条 Cache-Control")


def _check_astro_pages(root: Path, errors: list[str]) -> None:
    for rel in REQUIRED_HTML:
        if not (root / rel).is_file():
            errors.append(f"缺少路由 {rel}")
    for path in root.rglob("*.html"):
        rel = path.relative_to(root).as_posix()
        if rel.startswith("_astro/"):
            errors.append(f"_astro 里有 HTML: {rel}")
            continue
        text = path.read_text(encoding="utf-8")
        if '"/_astro/' in text or "'/_astro/" in text:
            errors.append(f"{rel} 仍有根路径 /_astro/")
    for rel in ("browse.html", "en/browse.html"):
        page = root / rel
        if not page.is_file():
            continue
        text = page.read_text(encoding="utf-8")
        if (
            "astro-island" in text
            or "component-url" in text
            or 'type="module"' in text
            or re.search(r'<script[^>]+src="[^"]+\.js"', text)
        ):
            errors.append(f"{rel} 含有客户端 JS bundle")
    if (root / "tags").exists() or (root / "categories").exists():
        errors.append("仍存在 tags/ 或 categories/")
    if list(root.glob("style.*.css")) or list(root.glob("app.*.js")):
        errors.append("astro 输出仍有根目录哈希 CSS/JS")
    sitemap = (root / "sitemap.xml").read_text(encoding="utf-8")
    if "/browse" in sitemap:
        errors.append("sitemap 收录了 /browse")
    for needle in (
        "/</loc>",
        "/en/</loc>",
        "/sources/</loc>",
        "/en/sources/</loc>",
        "/subscribe/</loc>",
        "/en/subscribe/</loc>",
        "/llms.txt</loc>",
        "/daily/latest.md</loc>",
        "/weekly/latest.md</loc>",
    ):
        if needle not in sitemap:
            errors.append(f"sitemap 缺少 {needle}")


def compare_dirs(python_dir: Path, astro_dir: Path) -> list[str]:
    errors: list[str] = []
    for rel in SHARED_FILES:
        left = python_dir / rel
        right = astro_dir / rel
        if not left.is_file() or not right.is_file():
            errors.append(f"缺少共享文件 {rel}")
            continue
        if left.read_bytes() != right.read_bytes():
            errors.append(f"字节不一致 {rel}")
    for directory in SHARED_DIRS:
        left_files = _files(python_dir, directory)
        right_files = _files(astro_dir, directory)
        if left_files != right_files:
            missing = sorted(left_files - right_files)
            extra = sorted(right_files - left_files)
            errors.append(
                f"{directory} 文件集合不同 missing={missing[:8]} extra={extra[:8]}"
            )
            continue
        for rel in sorted(left_files):
            if (python_dir / rel).read_bytes() != (astro_dir / rel).read_bytes():
                errors.append(f"字节不一致 {rel}")
    left_html = _html_routes(python_dir)
    right_html = _html_routes(astro_dir)
    missing_html = sorted(left_html - right_html)
    extra_html = sorted(right_html - left_html - {"404.html"})
    if missing_html:
        errors.append(f"astro 缺少 HTML {missing_html[:12]}")
    if extra_html:
        errors.append(f"astro 多出 HTML {extra_html[:12]}")
    _check_headers(astro_dir, errors)
    _check_astro_pages(astro_dir, errors)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="对比 python 与 astro 站点输出")
    parser.add_argument("--python-dir", required=True, type=Path)
    parser.add_argument("--astro-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    errors = compare_dirs(args.python_dir, args.astro_dir)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("compare ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
