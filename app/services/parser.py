from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.models.site import SiteRule


FALLBACK_CONTENT_SELECTORS = [
    "article",
    "main",
    "[role='main']",
    ".article",
    ".content",
    ".post-content",
    ".entry-content",
    ".main-content",
    ".container",
    "body",
]


def _clean_node(node) -> None:
    for tag in node.select("script, style, noscript, iframe, svg, canvas, nav, footer"):
        tag.decompose()


def _select_text(soup: BeautifulSoup, selector: str | None) -> str | None:
    if not selector:
        return None
    node = soup.select_one(selector)
    if node is None:
        return None
    _clean_node(node)
    return node.get_text(" ", strip=True) or None


def _select_html(soup: BeautifulSoup, selector: str | None) -> str | None:
    if not selector:
        return None
    node = soup.select_one(selector)
    if node is None:
        return None
    _clean_node(node)
    return str(node)


def _find_content_node(soup: BeautifulSoup, rule: SiteRule):
    if rule.detail_selector:
        node = soup.select_one(rule.detail_selector)
        if node is not None:
            return node
    if rule.content_selector:
        node = soup.select_one(rule.content_selector)
        if node is not None:
            return node
    for selector in FALLBACK_CONTENT_SELECTORS:
        node = soup.select_one(selector)
        if node is not None:
            return node
    return soup.body or soup


def extract_main_content(html: str, rule: SiteRule) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    node = _find_content_node(soup, rule)
    _clean_node(node)
    return {
        "content_text": node.get_text("\n", strip=True) or None,
        "content_html": str(node),
    }


def extract_detail_fields(html: str, rule: SiteRule) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    main_content = extract_main_content(html, rule)
    title = _select_text(soup, rule.title_selector)
    content_text = _select_text(soup, rule.content_selector) or main_content["content_text"]
    content_html = _select_html(soup, rule.content_selector) or main_content["content_html"]
    author = _select_text(soup, rule.author_selector)
    publish_time = _select_text(soup, rule.publish_time_selector)
    if not title and soup.title and soup.title.string:
        title = soup.title.string.strip()
    return {
        "title": title,
        "content_text": content_text,
        "content_html": content_html,
        "author": author,
        "publish_time": publish_time,
    }


def extract_detail_links(base_url: str, html: str, rule: SiteRule) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links: list[str] = []

    if rule.list_selector:
        nodes = soup.select(rule.list_selector)
    else:
        nodes = soup.select("a[href]")

    for node in nodes:
        href = node.get("href")
        if not href:
            continue
        full_url = urljoin(base_url, href)
        if full_url not in links:
            links.append(full_url)

    return links


def extract_next_page_url(base_url: str, html: str, rule: SiteRule) -> str | None:
    if not rule.next_page_selector:
        return None

    soup = BeautifulSoup(html, "html.parser")
    node = soup.select_one(rule.next_page_selector)
    if node is None:
        return None

    href = node.get("href")
    if not href:
        return None

    return urljoin(base_url, href)
