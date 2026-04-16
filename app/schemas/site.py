from pydantic import BaseModel


class SiteCreate(BaseModel):
    name: str
    code: str
    base_url: str
    domain: str
    category: str | None = None
    crawl_mode: int = 1
    charset: str | None = None
    remark: str | None = None


class SiteRuleCreate(BaseModel):
    rule_name: str
    list_url: str | None = None
    list_selector: str | None = None
    detail_selector: str | None = None
    title_selector: str | None = None
    content_selector: str | None = None
    author_selector: str | None = None
    publish_time_selector: str | None = None
    next_page_selector: str | None = None
    extract_type: str = "css"
    is_pagination: bool = False
    max_depth: int = 1


class RequestConfigUpdate(BaseModel):
    headers_json: dict | None = None
    cookies_json: dict | None = None
    user_agent: str | None = None
    proxy_enabled: bool = False
    timeout_ms: int | None = None
    retry_times: int | None = None
    sleep_min_ms: int | None = None
    sleep_max_ms: int | None = None
    rate_limit_per_minute: int | None = None


class RuleTestRequest(BaseModel):
    sample_url: str | None = None
    sample_html: str | None = None
