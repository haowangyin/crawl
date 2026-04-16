import hashlib

import httpx
from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.services.crawlers.base import BaseCrawler, CrawlResult


settings = get_settings()


class HttpCrawler(BaseCrawler):
    def fetch(self, url: str) -> CrawlResult:
        headers = {"User-Agent": settings.crawler_user_agent}
        with httpx.Client(timeout=settings.crawler_http_timeout, headers=headers, follow_redirects=True) as client:
            response = client.get(url)
            response.raise_for_status()

        html = response.text
        soup = BeautifulSoup(html, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else None
        content_text = soup.get_text("\n", strip=True)
        digest = hashlib.sha256(content_text.encode("utf-8")).hexdigest() if content_text else None
        summary = content_text[:500] if content_text else None
        return CrawlResult(
            url=str(response.url),
            status_code=response.status_code,
            title=title,
            content_text=content_text,
            content_html=html,
            content_hash=digest,
            summary=summary,
        )
