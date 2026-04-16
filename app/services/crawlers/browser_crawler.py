import hashlib

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from app.core.config import get_settings
from app.services.crawlers.base import BaseCrawler, CrawlResult


settings = get_settings()


class BrowserCrawler(BaseCrawler):
    def fetch(self, url: str) -> CrawlResult:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(user_agent=settings.crawler_user_agent)
            page.goto(url, wait_until="networkidle", timeout=settings.crawler_http_timeout * 1000)
            html = page.content()
            final_url = page.url
            browser.close()

        soup = BeautifulSoup(html, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else None
        content_text = soup.get_text("\n", strip=True)
        digest = hashlib.sha256(content_text.encode("utf-8")).hexdigest() if content_text else None
        summary = content_text[:500] if content_text else None
        return CrawlResult(
            url=final_url,
            status_code=200,
            title=title,
            content_text=content_text,
            content_html=html,
            content_hash=digest,
            summary=summary,
        )
