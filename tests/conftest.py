"""阅读页由 Astro 构建。数据面与订阅协议仍由 pytest 覆盖。"""

from __future__ import annotations


def pytest_addoption(parser):
    parser.addoption("--live", action="store_true", default=False, help="运行实抓探测")


def pytest_configure(config):
    if config.getoption("--live"):
        config.option.markexpr = "live"
