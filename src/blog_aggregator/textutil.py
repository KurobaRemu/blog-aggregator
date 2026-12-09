import html
import re

_HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
_TAG = re.compile(r"<[^>]+>")


def clean_text(value: str) -> str:
    text = html.unescape(value or "")
    return re.sub(r"\s+", " ", text).strip()


def plain_text(value: str | None) -> str:
    """去掉标签后再折叠空白。订阅流只用清洗后的纯文本摘录。"""
    return clean_text(_TAG.sub(" ", value or ""))


def han_ratio(text: str) -> float:
    """汉字占字母数字与汉字的比例。没有这类字符时为 0。"""
    sample = [char for char in text if char.isalnum() or _HAN.match(char)]
    if not sample:
        return 0.0
    return sum(1 for char in sample if _HAN.match(char)) / len(sample)
