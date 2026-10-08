import argparse
import json
import sys

from blog_aggregator.aggregate import aggregate
from blog_aggregator.models import Entry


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="聚合仍可订阅的后端工程博客")
    parser.parse_args(argv)
    entries, errors = aggregate()
    return render_result(entries, errors)
