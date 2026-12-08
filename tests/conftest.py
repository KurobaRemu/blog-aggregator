"""现有阅读页断言针对 Python 模板。生产缺省是 astro，由显式用例覆盖。"""

from __future__ import annotations

import os

os.environ.setdefault("SITE_RENDERER", "python")


def pytest_addoption(parser):
    parser.addoption("--live", action="store_true", default=False, help="运行实抓探测")


def pytest_configure(config):
    if config.getoption("--live"):
        config.option.markexpr = "live"
