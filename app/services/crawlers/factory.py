from app.services.crawlers.base import BaseCrawler
from app.services.crawlers.browser_crawler import BrowserCrawler
from app.services.crawlers.http_crawler import HttpCrawler


def get_crawler(crawl_mode: int) -> BaseCrawler:
    if crawl_mode == 2:
        return BrowserCrawler()
    return HttpCrawler()
