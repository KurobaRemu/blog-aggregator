"""把各源的时间归一成 ISO-8601 UTC。只有日期时记成当天 00:00:00Z。"""

import calendar
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

_ENGLISH_MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}


def to_iso_utc(moment: datetime) -> str:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc).replace(microsecond=0)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def date_only_iso(year: int, month: int, day: int) -> str:
    return f"{year:04d}-{month:02d}-{day:02d}T00:00:00Z"


def struct_to_iso(parsed) -> str:
    """feedparser 的 published_parsed 是 time.struct_time，且已经是 UTC。"""
    return datetime.fromtimestamp(calendar.timegm(parsed), timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def rfc822_to_iso(value: str) -> str:
    return to_iso_utc(parsedate_to_datetime(value))


def iso_to_utc(value: str) -> str:
    return to_iso_utc(datetime.fromisoformat(value.replace("Z", "+00:00")))


def english_date_to_iso(value: str) -> str:
    match = re.fullmatch(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})", value.strip())
    if match is None:
        raise ValueError(f"无法解析英文日期: {value}")
    month = _ENGLISH_MONTHS.get(match.group(1).lower())
    if month is None:
        raise ValueError(f"无法解析英文月份: {value}")
    return date_only_iso(int(match.group(3)), month, int(match.group(2)))


def chinese_date_to_iso(value: str) -> str:
    match = re.fullmatch(r"(\d{4})年(\d{1,2})月(\d{1,2})日", value.strip())
    if match is None:
        raise ValueError(f"无法解析中文日期: {value}")
    return date_only_iso(int(match.group(1)), int(match.group(2)), int(match.group(3)))


def calendar_day_to_iso(value: str) -> str:
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", value.strip())
    if match is None:
        raise ValueError(f"无法解析日期: {value}")
    return date_only_iso(int(match.group(1)), int(match.group(2)), int(match.group(3)))


def unix_seconds_to_iso(value: int | str) -> str:
    return datetime.fromtimestamp(int(value), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def unix_millis_to_iso(value: int | str) -> str:
    seconds = int(value) // 1000
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
