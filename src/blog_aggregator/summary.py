"""从 feed 摘要或列表正文里抽出一句原文，不改写。"""

import html
import re

_HEADINGS = {"背景", "introduction", "overview", "摘要", "abstract", "summary", "前言"}
_SPLIT = re.compile(r"(?<=[。！？])|(?<=[.!?])(?=\s|$)")
_BLOCK = re.compile(r"(?is)<(p|li|blockquote)\b[^>]*>(.*?)</\1>")
_ABBREV = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|Sr|Jr|Prof|Inc|Ltd|vs|etc|St|Gen)\.")
_LEADING_AUTHOR = re.compile(r"^By:?\s+(?:[A-Z][\w.'’\-]+)(?:\s+[A-Z][\w.'’\-]+){0,2}\s+")
_HEADING_PREFIX = re.compile(r"(?i)^(introduction|overview|abstract|summary|背景|摘要|前言)\b\s*")
_READ_MORE = re.compile(r"(?i)^(read more|continue reading|the post .+ appeared first)\b")


def plain_text(value: str) -> str:
    text = re.sub(r"(?is)<script\b[^>]*>.*?</script>", " ", value or "")
    text = re.sub(r"(?is)<style\b[^>]*>.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", "\x00", text)
    text = html.unescape(text)
    text = text.replace("\xa0", " ")
    text = re.sub(r"\x00+(?=[。！？，、；：.!?\s])", "", text)
    text = re.sub(r"(?<=[。！？，、；：.!?\s])\x00+", "", text)
    text = text.replace("\x00", " ")
    return re.sub(r"\s+", " ", text).strip()


def first_sentence(value: str, title: str = "") -> str:
    blocks = _blocks(value)
    if blocks:
        for block in blocks:
            sentence = _from_plain(block, title)
            if sentence:
                return sentence
        return ""
    return _from_plain(plain_text(value), title)


def _blocks(value: str) -> list[str]:
    text = re.sub(r"(?is)<script\b[^>]*>.*?</script>", " ", value or "")
    text = re.sub(r"(?is)<style\b[^>]*>.*?</style>", " ", text)
    if not _BLOCK.search(text):
        return []
    return [plain_text(match.group(2)) for match in _BLOCK.finditer(text)]


def _from_plain(plain: str, title: str) -> str:
    if not plain or _is_author_block(plain):
        return ""
    plain = _strip_title(plain, title)
    plain = _HEADING_PREFIX.sub("", plain).strip()
    plain = _LEADING_AUTHOR.sub("", plain).strip()
    plain = _HEADING_PREFIX.sub("", plain).strip()
    protected = _ABBREV.sub(lambda match: match.group(0).replace(".", "\x00"), plain)
    for part in _SPLIT.split(protected):
        sentence = part.replace("\x00", ".").strip(" \"'“”‘’")
        if _keep(sentence) and sentence != _title_prefix(title):
            return sentence
    return ""


def _strip_title(plain: str, title: str) -> str:
    prefix = _title_prefix(title)
    if prefix and plain.startswith(prefix):
        return plain[len(prefix) :].lstrip(" :—-–")
    return plain


def _title_prefix(title: str) -> str:
    collapsed = re.sub(r"\s+", " ", title or "").strip()
    return collapsed.rstrip(".… ")


def _is_author_block(plain: str) -> bool:
    if plain.count("|") >= 2:
        return True
    if re.match(r"(?i)^written by\b", plain) and plain.count(".") <= 1 and len(plain) < 300:
        return True
    if re.match(r"(?i)^by\s*:", plain):
        return True
    # 不用忽略大小写：[A-Z] 在 (?i) 下会把 “By the time” 当成作者行。
    if re.match(r"^By\s+[A-Z]", plain) and len(plain) < 180 and plain.count(".") <= 1:
        return True
    if re.match(r"(?i)^(co-authors|authors|author)\s*:", plain):
        return True
    return False


def _keep(sentence: str) -> bool:
    if len(sentence) < 16:
        return False
    if sentence.lower().strip(" .:：") in _HEADINGS:
        return False
    if sentence.count("|") >= 2 or sentence.count(";") >= 3:
        return False
    if _READ_MORE.match(sentence):
        return False
    if re.search(r"(?i)\bthis post was reviewed and updated\b", sentence):
        return False
    return re.search(r"[A-Za-z\u4e00-\u9fff]", sentence) is not None
