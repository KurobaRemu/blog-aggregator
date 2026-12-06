def pytest_addoption(parser):
    parser.addoption("--live", action="store_true", default=False, help="运行实抓探测")


def pytest_configure(config):
    if config.getoption("--live"):
        config.option.markexpr = "live"
