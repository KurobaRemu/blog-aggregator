#!/usr/bin/env python3
"""Fetch, validate, and normalize self-hosted 32x32 PNG favicons for sources.

Requires Python 3.11+ (stdlib tomllib) and ImageMagick (`magick`).

Usage:
    /opt/homebrew/bin/python3 scripts/fetch_favicons.py
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

# Official brand domains for company/team blogs hosted on Medium, FeedBurner,
# GitHub Pages, subdomains, or API endpoints so we get authentic brand logos
# instead of generic hosting platform icons.
BRAND_DOMAIN_OVERRIDES: dict[str, str] = {
    "netflix": "netflix.com",
    "meta": "meta.com",
    "airbnb": "airbnb.com",
    "pinterest": "pinterest.com",
    "pinterest-2": "pinterest.com",
    "databricks": "databricks.com",
    "discord": "discord.com",
    "cloudflare": "cloudflare.com",
    "cloudflare-2": "cloudflare.com",
    "slack": "slack.com",
    "slack-2": "slack.com",
    "lyft": "lyft.com",
    "dropbox": "dropbox.com",
    "google-cloud": "cloud.google.com",
    "aws": "aws.amazon.com",
    "aws-architecture": "aws.amazon.com",
    "aws-database": "aws.amazon.com",
    "stripe": "stripe.com",
    "stripe-stripe-com": "stripe.com",
    "shopify": "shopify.com",
    "aliyun-mysql-monthly": "aliyun.com",
    "meituan": "meituan.com",
    "uber": "uber.com",
    "linkedin": "linkedin.com",
    "volcengine": "volcengine.com",
    "oceanbase": "oceanbase.com",
    "jdcloud": "jdcloud.com",
    "baidu-cloud": "cloud.baidu.com",
    "mimo": "xiaomi.com",
    "appnexus": "xandr.com",
    "artsy": "artsy.net",
    "badoo": "bumble.com",
    "bandcamp": "bandcamp.com",
    "bbc": "bbc.co.uk",
    "capgemini": "capgemini.com",
    "criteo": "criteo.com",
    "ebay": "ebay.com",
    "efounders": "hexa.com",
    "expedia": "expedia.com",
    "feedzai": "feedzai.com",
    "flickr": "flickr.com",
    "github-old": "github.com",
    "grab": "grab.com",
    "grofers": "blinkit.com",
    "groupon": "groupon.com",
    "harry-s": "harrys.com",
    "helpshift": "helpshift.com",
    "hootsuite": "hootsuite.com",
    "housing-com": "housing.com",
    "indeed": "indeed.com",
    "instacart": "instacart.com",
    "jane-street": "janestreet.com",
    "jobteaser": "jobteaser.com",
    "khan-academy": "khanacademy.org",
    "kogan-com": "kogan.com",
    "microsoft-python-engineering": "microsoft.com",
    "new-york-times": "nytimes.com",
    "nvidia": "nvidia.com",
    "okta": "okta.com",
    "olx": "olx.com",
    "opendns": "cisco.com",
    "palantir": "palantir.com",
    "panorama-education": "panoramaed.com",
    "paypal": "paypal.com",
    "postman": "postman.com",
    "rea-group": "rea-group.com",
    "retailmenot": "retailmenot.com",
    "skyscanner": "skyscanner.net",
    "soundcloud": "soundcloud.com",
    "spotify": "spotify.com",
    "squarespace": "squarespace.com",
    "stack-overflow": "stackoverflow.com",
    "stitch-fix": "stitchfix.com",
    "strava": "strava.com",
    "surveymonkey": "surveymonkey.com",
    "target": "target.com",
    "thoughtbot": "thoughtbot.com",
    "thumbtack": "thumbtack.com",
    "tinder": "tinder.com",
    "transferwise": "wise.com",
    "trivago": "trivago.com",
    "truecar": "truecar.com",
    "tumblr": "tumblr.com",
    "twilio": "twilio.com",
    "vinted": "vinted.com",
    "vngrs": "vngrs.com",
    "wealthfront": "wealthfront.com",
    "wemake-services": "wemake.services",
    "wingify": "vwo.com",
    "xing": "xing.com",
    "yahoo": "yahoo.com",
    "yammer": "microsoft.com",
    "zendesk": "zendesk.com",
    "android": "android.com",
    "bootstrap-com": "getbootstrap.com",
    "crystal": "crystal-lang.org",
    "jooq": "jooq.org",
    "kotlin": "kotlinlang.org",
    "laravel": "laravel.com",
    "net": "dotnet.microsoft.com",
    "red": "red-lang.org",
    "rocksdb": "rocksdb.org",
    "rust": "rust-lang.org",
    "real-python": "realpython.com",
    "codrops": "tympanus.net",
    "nshipster": "nshipster.com",
    "stack-abuse": "stackabuse.com",
    "the-daily-wtf": "thedailywtf.com",
    "sitepoint": "sitepoint.com",
    "serverless": "serverless.com",
    "pubnub": "pubnub.com",
    "auth0": "auth0.com",
    "canva": "canva.com",
    "confluent": "confluent.io",
    "deliveroo": "deliveroo.co.uk",
    "gocardless": "gocardless.com",
    "hubspot": "hubspot.com",
    "nextdoor": "nextdoor.com",
    "postmark": "postmarkapp.com",
    "adroll": "adroll.com",
    "benchling": "benchling.com",
    "blender": "blender.org",
    "evil-martians": "evilmartians.com",
    "finn-no": "finn.no",
    "maptiler": "maptiler.com",
    "medium": "medium.com",
    "csc-it-center-for-science-cloud-team": "csc.fi",
    "daily-js": "medium.com",
    "openai-engineering": "openai.com",
    "anthropic-engineering": "anthropic.com",
    "google-deepmind": "deepmind.google",
    "huggingface": "huggingface.co",
    "langchain": "langchain.com",
    "cursor": "cursor.com",
    "vercel": "vercel.com",
    "fly-io": "fly.io",
    "clickhouse": "clickhouse.com",
    "tigerbeetle": "tigerbeetle.com",
    "supabase": "supabase.com",
    "planetscale": "planetscale.com",
    "adyen": "adyen.com",
    "myntra": "myntra.com",
    "walmart-global-tech": "walmart.com",
    "mercado-libre": "mercadolibre.com",
    "microsoft-data-science": "microsoft.com",
    "mozilla-hacks": "mozilla.org",
    "alex-kladov": "matklad.github.io",
    "bogdan-ionescu": "bogdanthegeek.github.io",
    "cameron-kaiser": "oldvcr.blogspot.com",
}

GENERIC_HOST_SUFFIXES = (
    "medium.com",
    "blogspot.com",
    "wordpress.com",
    "feedburner.com",
    "tumblr.com",
    "github.io",
)

_LINK_TAG_RE = re.compile(r"<link\b[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(
    r"""([a-zA-Z0-9_-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))"""
)


def _is_generic_host(host: str) -> bool:
    h = host.lower().strip(".")
    return any(h == suffix or h.endswith("." + suffix) for suffix in GENERIC_HOST_SUFFIXES)


def _fetch_bytes(url: str, *, timeout: float = 8.0, max_bytes: int = 2_000_000) -> tuple[bytes, str] | None:
    req = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "image/avif,image/webp,image/png,image/svg+xml,image/*,*/*;q=0.8",
        },
    )
    try:
        with urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            if status >= 400:
                return None
            ctype = (resp.headers.get("Content-Type") or "").lower()
            data = resp.read(max_bytes + 1)
            if not data or len(data) > max_bytes:
                return None
            return data, ctype
    except Exception:
        return None


def _is_placeholder_svg(raw: bytes) -> bool:
    if len(raw) < 400 and b"fill=\"#808080\"" in raw and b">f</text>" in raw:
        return True
    return False


def _guess_ext(raw: bytes, ctype: str) -> str:
    head = raw[:512].lstrip()
    if "svg" in ctype or b"<svg" in head.lower():
        return ".svg"
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if raw[:4] in (b"\x00\x00\x01\x00", b"\x00\x00\x02\x00"):
        return ".ico"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return ".webp"
    if raw[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if raw[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if "icon" in ctype:
        return ".ico"
    if "png" in ctype:
        return ".png"
    if "webp" in ctype:
        return ".webp"
    if "jpeg" in ctype or "jpg" in ctype:
        return ".jpg"
    return ".img"


def _normalize_to_32px_png(raw: bytes, ctype: str) -> bytes | None:
    head = raw[:512].lstrip().lower()
    if (
        head.startswith(b"<!doctype")
        or head.startswith(b"<html")
        or head.startswith(b"{")
        or _is_placeholder_svg(raw)
    ):
        return None

    ext = _guess_ext(raw, ctype)
    with tempfile.TemporaryDirectory() as tmp:
        in_path = Path(tmp) / f"in{ext}"
        out_path = Path(tmp) / "out.png"
        in_path.write_bytes(raw)

        # Inspect dimensions and select largest frame for ICO/multi-frame images
        ident = subprocess.run(
            ["magick", "identify", "-format", "%p %w %h\n", str(in_path)],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        if ident.returncode != 0 or not ident.stdout.strip():
            return None

        best_idx = 0
        best_area = 0
        best_w = 0
        best_h = 0
        for line in ident.stdout.strip().splitlines():
            parts = line.split()
            if len(parts) < 3:
                continue
            try:
                idx, w, h = int(parts[0]), int(parts[1]), int(parts[2])
            except ValueError:
                continue
            if w * h >= best_area:
                best_area = w * h
                best_idx = idx
                best_w = w
                best_h = h

        if best_w < 16 or best_h < 16:
            return None

        src_spec = str(in_path) if ext == ".svg" else f"{in_path}[{best_idx}]"
        cmd = ["magick"]
        if ext == ".svg":
            cmd.extend(["-background", "none", "-density", "192"])
        cmd.extend(
            [
                src_spec,
                "-alpha",
                "set",
                "-resize",
                "32x32",
                "-background",
                "none",
                "-gravity",
                "center",
                "-extent",
                "32x32",
                "-strip",
                "-define",
                "png:compression-level=9",
                f"PNG32:{out_path}",
            ]
        )
        proc = subprocess.run(cmd, capture_output=True, timeout=10, check=False)
        if proc.returncode != 0 or not out_path.is_file():
            return None

        # Reject blank / nearly empty images (check unique colors + mean alpha)
        stat = subprocess.run(
            ["magick", "identify", "-format", "%k %[fx:mean.a]", str(out_path)],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        if stat.returncode == 0 and stat.stdout.strip():
            parts = stat.stdout.strip().split()
            if len(parts) == 2:
                try:
                    ncolors = int(parts[0])
                    mean_a = float(parts[1])
                    if mean_a < 0.05:
                        return None
                    if ncolors <= 1 and mean_a > 0.95:
                        return None
                except ValueError:
                    pass

        # Optimize file size with palette quantization if large (> 2.5 KB)
        png_bytes = out_path.read_bytes()
        if len(png_bytes) > 2500:
            opt_path = Path(tmp) / "opt.png"
            opt = subprocess.run(
                [
                    "magick",
                    str(out_path),
                    "-colors",
                    "128",
                    "-strip",
                    "-define",
                    "png:compression-level=9",
                    str(opt_path),
                ],
                capture_output=True,
                timeout=8,
                check=False,
            )
            if opt.returncode == 0 and opt_path.is_file():
                cand = opt_path.read_bytes()
                if 100 <= len(cand) < len(png_bytes):
                    png_bytes = cand

        if len(png_bytes) < 100:
            return None
        return png_bytes


def _extract_html_icons(html_bytes: bytes, base_url: str) -> list[str]:
    text = html_bytes[:120_000].decode("utf-8", errors="ignore")
    found: list[tuple[int, str]] = []
    for match in _LINK_TAG_RE.finditer(text):
        attrs: dict[str, str] = {}
        for am in _ATTR_RE.finditer(match.group(0)):
            attrs[am.group(1).lower()] = am.group(2) or am.group(3) or am.group(4) or ""
        rel = attrs.get("rel", "").lower()
        href = attrs.get("href", "").strip()
        if not href or href.startswith("data:") or "icon" not in rel:
            continue
        score = 50
        if "apple-touch-icon" in rel:
            score = 80
        if href.lower().endswith(".png"):
            score += 15
        elif href.lower().endswith(".svg"):
            score += 10
        abs_url = urljoin(base_url, href)
        if abs_url.startswith(("http://", "https://")):
            found.append((score, abs_url))
    found.sort(key=lambda item: -item[0])
    out: list[str] = []
    for _score, u in found:
        if u not in out:
            out.append(u)
    return out[:3]


def _target_domain(src: dict[str, object]) -> tuple[str | None, bool]:
    sid = str(src["id"])
    if sid in BRAND_DOMAIN_OVERRIDES:
        return BRAND_DOMAIN_OVERRIDES[sid], True
    raw_url = str(src.get("link_base") or src.get("url") or "")
    host = (urlparse(raw_url).hostname or "").lower()
    if not host:
        return None, False
    if _is_generic_host(host):
        return None, False
    return host, False


def _fetch_one(src: dict[str, object]) -> tuple[str, bytes | None, str]:
    sid = str(src["id"])
    domain, _is_override = _target_domain(src)
    if not domain:
        return sid, None, "generic-host-skipped"

    candidates = [
        f"https://favicon.im/{domain}?larger=true",
        f"https://favicon.im/{domain}",
        f"https://{domain}/apple-touch-icon.png",
        f"https://{domain}/favicon.ico",
    ]

    for url in candidates:
        fetched = _fetch_bytes(url, timeout=8.0)
        if not fetched:
            continue
        png = _normalize_to_32px_png(fetched[0], fetched[1])
        if png is not None:
            return sid, png, url

    # Last fallback: parse homepage <link rel="icon">
    page_url = f"https://{domain}/"
    fetched_html = _fetch_bytes(page_url, timeout=6.0, max_bytes=250_000)
    if fetched_html and "html" in fetched_html[1]:
        for icon_url in _extract_html_icons(fetched_html[0], page_url):
            fetched = _fetch_bytes(icon_url, timeout=6.0)
            if not fetched:
                continue
            png = _normalize_to_32px_png(fetched[0], fetched[1])
            if png is not None:
                return sid, png, icon_url

    return sid, None, "miss"


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch self-hosted 32x32 PNG favicons.")
    parser.add_argument("--sources", default="sources.toml", help="Path to sources.toml")
    parser.add_argument("--out", default="src/blog_aggregator/assets/icons", help="Output icon directory")
    parser.add_argument("--workers", type=int, default=16, help="Concurrent worker threads")
    parser.add_argument("--force", action="store_true", help="Re-fetch existing icons")
    args = parser.parse_args()

    sources_path = Path(args.sources)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    with sources_path.open("rb") as f:
        sources = tomllib.load(f)["sources"]

    todo = [
        s for s in sources
        if args.force or not (out_dir / f"{s['id']}.png").is_file()
    ]
    print(f"Total sources: {len(sources)}, to fetch: {len(todo)}")

    results: dict[str, bytes] = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(_fetch_one, s): s for s in todo}
        done = 0
        for fut in as_completed(futs):
            done += 1
            sid, png, _src = fut.result()
            if png is not None:
                results[sid] = png
            if done % 40 == 0 or done == len(todo):
                print(f"  progress: {done}/{len(todo)} (valid so far: {len(results)})")

    # Reject any hash duplicated across >= 5 unrelated domains (generic hosting icon)
    by_id = {s["id"]: s for s in sources}
    hash_domains: dict[str, set[str]] = {}
    for sid, png in results.items():
        h = hashlib.sha256(png).hexdigest()
        dom, _ = _target_domain(by_id[sid])
        hash_domains.setdefault(h, set()).add(dom or sid)
    duplicate_generic = {h for h, doms in hash_domains.items() if len(doms) >= 5}
    if duplicate_generic:
        print(f"Filtering {len(duplicate_generic)} generic duplicate hash(es)")

    written = 0
    for sid, png in sorted(results.items()):
        h = hashlib.sha256(png).hexdigest()
        if h in duplicate_generic:
            continue
        (out_dir / f"{sid}.png").write_bytes(png)
        written += 1

    existing_ids = {p.stem for p in out_dir.glob("*.png")}
    comp_total = sum(1 for s in sources if s.get("source_type") == "company")
    comp_have = sum(1 for s in sources if s.get("source_type") == "company" and s["id"] in existing_ids)
    ind_total = sum(1 for s in sources if s.get("source_type") == "individual")
    ind_have = sum(1 for s in sources if s.get("source_type") == "individual" and s["id"] in existing_ids)
    total_bytes = sum(p.stat().st_size for p in out_dir.glob("*.png"))
    print(
        f"Done! wrote={written}, total_icons={len(existing_ids)}/{len(sources)} "
        f"(company={comp_have}/{comp_total}, individual={ind_have}/{ind_total}), "
        f"size={total_bytes / 1024:.1f} KB"
    )
    missing_comp = [s["id"] for s in sources if s.get("source_type") == "company" and s["id"] not in existing_ids]
    if missing_comp:
        print(f"Missing company icons ({len(missing_comp)}): {', '.join(missing_comp)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
