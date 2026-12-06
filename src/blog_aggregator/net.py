import re

import httpx

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
}


def client(*, timeout: float = 40.0) -> httpx.Client:
    return httpx.Client(
        headers=HEADERS,
        follow_redirects=True,
        timeout=httpx.Timeout(timeout, connect=min(15.0, timeout)),
    )


def _challenge(body: bytes) -> bool:
    head = body[:4000].decode("utf-8", "replace")
    match = re.search(r"<title[^>]*>(.*?)</title>", head, re.I | re.S)
    title = match.group(1).lower() if match else head[:300].lower()
    return "just a moment" in title or "attention required" in title


def fetch(http: httpx.Client, url: str) -> bytes:
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            response = http.get(url)
        except httpx.TransportError as exc:
            last_error = exc
            if attempt == 0:
                continue
            raise RuntimeError(f"请求失败 {url}: {exc}") from exc
        if response.status_code >= 400:
            raise RuntimeError(f"HTTP {response.status_code} {url}")
        body = response.content
        if _challenge(body):
            raise RuntimeError(f"验证页 {url}")
        return body
    raise RuntimeError(f"请求失败 {url}: {last_error}")
