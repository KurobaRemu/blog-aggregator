"""定位 Astro 工程并调用 pnpm。不通过安装位置找 web/。"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

RENDERERS = ("astro", "python")


def resolve_renderer(renderer: str | None) -> str:
    """显式参数优先，否则读 SITE_RENDERER，缺省 astro。"""
    raw = renderer if renderer is not None else os.environ.get("SITE_RENDERER", "astro")
    value = raw.strip().lower()
    if value not in RENDERERS:
        raise ValueError(f"SITE_RENDERER 无效: {raw}")
    return value


def _is_web_dir(path: Path) -> bool:
    if not (path / "package.json").is_file():
        return False
    return (path / "astro.config.ts").is_file() or (path / "astro.config.mjs").is_file()


def _discover_web_dir(start: Path) -> Path:
    current = start.resolve()
    if _is_web_dir(current):
        return current
    for directory in (current, *current.parents):
        candidate = directory / "web"
        if _is_web_dir(candidate):
            return candidate
    return current / "web"


def resolve_web_dir(web_dir: str | Path | None = None) -> Path:
    """SITE_WEB_DIR、显式路径，或从当前工作目录向上找 web/。

    pip install . 不是 editable 时，包文件在 site-packages，不能用 __file__。
    """
    if web_dir is not None:
        candidate = Path(web_dir).expanduser()
    elif os.environ.get("SITE_WEB_DIR"):
        candidate = Path(os.environ["SITE_WEB_DIR"]).expanduser()
    else:
        candidate = _discover_web_dir(Path.cwd())
    resolved = candidate.resolve()
    if not _is_web_dir(resolved):
        raise ValueError(
            "找不到 Astro 工程（需要 package.json 与 astro.config.ts）："
            f"{resolved}。请在仓库根目录运行，或设置 SITE_WEB_DIR。"
        )
    return resolved


def build_astro_dist(
    db_path: str | Path,
    web_dir: Path,
    *,
    verdicts_path: str | Path | None,
    sources: object,
    now: object,
    site_origin: str | None,
) -> Path:
    """导出 contract 并执行 pnpm build。非 0 退出直接抛错，不返回残缺 dist。"""
    from blog_aggregator.site_export import export_site

    generated = web_dir / ".generated"
    export_site(
        db_path,
        generated,
        verdicts_path=verdicts_path,
        sources=sources,  # type: ignore[arg-type]
        now=now,  # type: ignore[arg-type]
        site_origin=site_origin,
    )
    env = os.environ.copy()
    env["SITE_DATA_DIR"] = str(generated.resolve())
    completed = subprocess.run(
        ["pnpm", "--dir", str(web_dir), "build"],
        cwd=web_dir,
        env=env,
        check=False,
    )
    if completed.returncode != 0:
        raise ValueError(
            f"Astro 构建失败（退出码 {completed.returncode}），已中止，不会发布残缺站点"
        )
    dist = web_dir / "dist"
    if not (dist / "index.html").is_file():
        raise ValueError("Astro 构建没有产出 index.html，已中止，不会发布残缺站点")
    return dist


def merge_astro_dist(dist: Path, out: Path) -> None:
    """把 HTML 与 /_astro 拷进输出目录，不动 data/ 与 icons/。"""
    if not (dist / "index.html").is_file():
        raise ValueError("Astro dist 缺少 index.html")
    for name in ("index.html", "browse.html", "feed.xml"):
        target = out / name
        if target.is_file() or target.is_symlink():
            target.unlink()
    for name in ("en", "sources", "subscribe", "_astro", "tags", "categories"):
        target = out / name
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
    for stale in list(out.glob("*.css")) + list(out.glob("*.js")):
        if stale.is_file():
            stale.unlink()
    for child in dist.iterdir():
        if child.name in {"data", "icons"} or child.name.startswith("."):
            continue
        dest = out / child.name
        if child.is_dir() and not child.is_symlink():
            shutil.copytree(child, dest, symlinks=True)
        else:
            shutil.copy2(child, dest, follow_symlinks=False)
