from dataclasses import dataclass


@dataclass
class CrawlResult:
    url: str
    status_code: int | None
    title: str | None
    content_text: str | None
    content_html: str | None
    author: str | None = None
    publish_time: str | None = None
    content_hash: str | None = None
    summary: str | None = None


class BaseCrawler:
    def fetch(self, url: str) -> CrawlResult:
        raise NotImplementedError
