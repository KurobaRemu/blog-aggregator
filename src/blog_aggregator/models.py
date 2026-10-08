from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    title: str
    url: str
    published_at: str
    source: str
    blurb: str = ""

    def as_dict(self) -> dict[str, str]:
        return {
            "title": self.title,
            "url": self.url,
            "published_at": self.published_at,
            "source": self.source,
        }
