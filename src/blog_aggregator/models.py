from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    title: str
    url: str
    published_at: str
    source: str
    summary: str | None = None
    categories: tuple[str, ...] = ()
    filter_reason: str | None = None

    def as_dict(self) -> dict[str, str]:
        """CLI 的 JSON 输出保持原有四个字段，不暴露内部扩展字段。"""
        return {
            "title": self.title,
            "url": self.url,
            "published_at": self.published_at,
            "source": self.source,
        }
