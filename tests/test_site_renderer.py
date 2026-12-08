"""Astro 渲染编排：目录定位、失败阻断，以及和 Python 数据面的字节对比。"""

from __future__ import annotations

import importlib.util
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from blog_aggregator.catalog import Source
from blog_aggregator.models import Entry
from blog_aggregator.site import build_site
from blog_aggregator.site_renderer import resolve_renderer, resolve_web_dir
from blog_aggregator.store import Store

REPO = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)


def _compare():
    spec = importlib.util.spec_from_file_location(
        "compare_sites", REPO / "scripts" / "compare_sites.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _source(source_id: str, name: str, source_type: str = "company") -> Source:
    return Source(
        id=source_id,
        name=name,
        kind="feed",
        url=f"https://{source_id}.example/feed",
        link_base=f"https://{source_id}.example/",
        source_type=source_type,
    )


def _seed(db_path: Path) -> None:
    with Store(db_path) as store:
        store.save_source_result(
            "alpha-co",
            [
                Entry(
                    "Cache Layers",
                    "https://alpha.example/keep",
                    "2026-12-07T00:00:00Z",
                    "Alpha",
                )
            ],
            fetched_at="2026-12-08T03:04:05Z",
        )


def test_default_renderer_is_astro(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SITE_RENDERER", raising=False)
    assert resolve_renderer(None) == "astro"
    assert resolve_renderer("python") == "python"
    with pytest.raises(ValueError, match="SITE_RENDERER"):
        resolve_renderer("react")


def test_web_dir_follows_cwd_not_install_location(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout = tmp_path / "checkout"
    web = checkout / "web"
    web.mkdir(parents=True)
    (web / "package.json").write_text("{}\n", encoding="utf-8")
    (web / "astro.config.ts").write_text("export default {}\n", encoding="utf-8")
    nested = checkout / "data-branch"
    nested.mkdir()
    monkeypatch.delenv("SITE_WEB_DIR", raising=False)
    monkeypatch.chdir(nested)
    found = resolve_web_dir()
    package_root = Path(__import__("blog_aggregator").__file__).resolve().parent
    assert found == web.resolve()
    assert package_root not in found.parents
    assert found != (REPO / "web").resolve()


def test_site_web_dir_overrides_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    web = tmp_path / "custom" / "web"
    web.mkdir(parents=True)
    (web / "package.json").write_text("{}\n", encoding="utf-8")
    (web / "astro.config.ts").write_text("export default {}\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SITE_WEB_DIR", str(web))
    assert resolve_web_dir() == web.resolve()


def test_failed_astro_build_writes_no_html(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    web = tmp_path / "checkout" / "web"
    web.mkdir(parents=True)
    (web / "package.json").write_text("{}\n", encoding="utf-8")
    (web / "astro.config.ts").write_text("export default {}\n", encoding="utf-8")
    monkeypatch.setenv("SITE_WEB_DIR", str(web))

    def fail(*args, **kwargs):
        return subprocess.CompletedProcess(args[0] if args else [], 9)

    monkeypatch.setattr("blog_aggregator.site_renderer.subprocess.run", fail)
    db_path = tmp_path / "entries.db"
    _seed(db_path)
    out = tmp_path / "site"
    with pytest.raises(ValueError, match="不会发布残缺站点"):
        build_site(
            db_path,
            out,
            sources=(_source("alpha-co", "Alpha Co"),),
            now=NOW,
            renderer="astro",
        )
    assert not (out / "index.html").exists()
    assert (web / ".generated" / "manifest.json").is_file()


def test_astro_matches_python_data_plane(tmp_path: Path) -> None:
    db_path = tmp_path / "entries.db"
    _seed(db_path)
    sources = (
        _source("alpha-co", "Alpha Co"),
        _source("beta-person", "Beta Person", "individual"),
    )
    python_dir = tmp_path / "python"
    astro_dir = tmp_path / "astro"
    build_site(
        db_path,
        python_dir,
        sources=sources,
        now=NOW,
        renderer="python",
        site_origin="https://blog-aggregator.pages.dev",
    )
    build_site(
        db_path,
        astro_dir,
        sources=sources,
        now=NOW,
        renderer="astro",
        site_origin="https://blog-aggregator.pages.dev",
    )
    errors = _compare().compare_dirs(python_dir, astro_dir)
    assert errors == []
    assert (astro_dir / "feed.xml").read_bytes() == (
        astro_dir / "feed" / "rss" / "zh.xml"
    ).read_bytes()
    assert b'"reason"' not in (astro_dir / "data" / "entries.json").read_bytes()
