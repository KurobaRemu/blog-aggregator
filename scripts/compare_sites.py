#!/usr/bin/env python3
"""检查一次 Astro 构建的阅读页契约、缓存头和数据面文件。"""

from __future__ import annotations

import argparse
import json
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
SHARED_DIRS = ("feed", "digest", "daily", "weekly", "archive", "skill", "opml")
REQUIRED_HTML = (
    "index.html",
    "browse.html",
    "en/index.html",
    "en/browse.html",
    "sources/index.html",
    "en/sources/index.html",
    "subscribe/index.html",
    "en/subscribe/index.html",
    "404.html",
)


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


def check_site(root: Path) -> list[str]:
    """校验单个 Astro 站点：路由、相对资源、缓存头、v3 索引和订阅文件。"""
    errors: list[str] = []
    for rel in SHARED_FILES:
        if not (root / rel).is_file():
            errors.append(f"缺少 {rel}")
    for directory in SHARED_DIRS:
        if not (root / directory).exists():
            errors.append(f"缺少目录 {directory}")
    payload_path = root / "data" / "entries.json"
    if payload_path.is_file():
        raw = payload_path.read_bytes()
        if b'"reason"' in raw:
            errors.append("entries.json 含 reason")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            errors.append("entries.json 不是 JSON")
        else:
            if payload.get("version") != 3:
                errors.append("entries.json 不是 v3")
    feed = root / "feed.xml"
    zh_rss = root / "feed" / "rss" / "zh.xml"
    if feed.is_file() and zh_rss.is_file():
        # /feed.xml 与中文 RSS 条目相同，self 指向自己。
        aliased = feed.read_text(encoding="utf-8").replace(
            "/feed.xml", "/feed/rss/zh.xml"
        )
        if aliased != zh_rss.read_text(encoding="utf-8"):
            errors.append("feed.xml 与 feed/rss/zh.xml 不一致")
        elif 'href="' not in feed.read_text(encoding="utf-8") or "/feed.xml" not in feed.read_text(
            encoding="utf-8"
        ):
            errors.append("feed.xml 的 self 没有指向 /feed.xml")
    _check_headers(root, errors)
    _check_astro_pages(root, errors)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="检查 Astro 站点输出契约")
    parser.add_argument("--dir", required=True, type=Path)
    args = parser.parse_args(argv)
    errors = check_site(args.dir)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("compare ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
