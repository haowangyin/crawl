from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.response import page_result, success
from app.models.site import Site, SiteRequestConfig, SiteRule
from app.models.user import User
from app.schemas.site import RequestConfigUpdate, RuleTestRequest, SiteCreate, SiteRuleCreate
from app.services.crawlers.browser_crawler import BrowserCrawler
from app.services.crawlers.http_crawler import HttpCrawler
from app.services.parser import extract_detail_fields, extract_detail_links


router = APIRouter()


@router.get("/sites")
def list_sites(
    page: int = 1,
    pageSize: int = 20,
    name: str | None = None,
    code: str | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(Site)
    if name:
        stmt = stmt.where(Site.name.ilike(f"%{name}%"))
    if code:
        stmt = stmt.where(Site.code.ilike(f"%{code}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [{"id": row.id, "name": row.name, "code": row.code, "domain": row.domain, "status": row.status} for row in rows]
    return page_result(items, page, pageSize, total=total)


@router.post("/sites")
def create_site(
    payload: SiteCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> dict:
    site = Site(**payload.model_dump(), created_by=current_user.id, status=1)
    db.add(site)
    db.commit()
    db.refresh(site)
    return success({"id": site.id, **payload.model_dump()}, message="site created")


@router.get("/sites/{site_id}")
def get_site(site_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    site = db.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found")
    return success({"id": site.id, "name": site.name, "code": site.code, "domain": site.domain, "status": site.status})


@router.put("/sites/{site_id}")
def update_site(
    site_id: int,
    payload: SiteCreate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    site = db.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found")
    for key, value in payload.model_dump().items():
        setattr(site, key, value)
    db.add(site)
    db.commit()
    return success({"id": site_id, **payload.model_dump()}, message="site updated")


@router.delete("/sites/{site_id}")
def delete_site(site_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    site = db.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found")
    db.delete(site)
    db.commit()
    return success({"id": site_id}, message="site deleted")


@router.put("/sites/{site_id}/status")
def update_site_status(
    site_id: int,
    status_value: int = Body(..., embed=True),
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    site = db.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found")
    site.status = status_value
    db.add(site)
    db.commit()
    return success({"id": site_id, "status": status_value}, message="status updated")


@router.get("/sites/{site_id}/rules")
def list_site_rules(site_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    rows = db.scalars(select(SiteRule).where(SiteRule.site_id == site_id).order_by(SiteRule.id.desc())).all()
    return success([{"id": row.id, "siteId": row.site_id, "ruleName": row.rule_name, "extractType": row.extract_type} for row in rows])


@router.post("/sites/{site_id}/rules")
def create_site_rule(
    site_id: int,
    payload: SiteRuleCreate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    rule = SiteRule(site_id=site_id, **payload.model_dump(), status=1, version=1)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return success({"id": rule.id, "siteId": site_id, **payload.model_dump()}, message="rule created")


@router.get("/rules/{rule_id}")
def get_rule(rule_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    rule = db.get(SiteRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    return success({"id": rule.id, "siteId": rule.site_id, "ruleName": rule.rule_name, "extractType": rule.extract_type})


@router.put("/rules/{rule_id}")
def update_rule(
    rule_id: int,
    payload: SiteRuleCreate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    rule = db.get(SiteRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    for key, value in payload.model_dump().items():
        setattr(rule, key, value)
    rule.version += 1
    db.add(rule)
    db.commit()
    return success({"id": rule_id, **payload.model_dump(), "version": rule.version}, message="rule updated")


@router.delete("/rules/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    rule = db.get(SiteRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    db.delete(rule)
    db.commit()
    return success({"id": rule_id}, message="rule deleted")


@router.post("/rules/{rule_id}/test")
def test_rule(
    rule_id: int,
    payload: RuleTestRequest,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    rule = db.get(SiteRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    site = db.get(Site, rule.site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found")

    html = payload.sample_html
    final_url = payload.sample_url or rule.list_url or site.base_url
    status_code: int | None = None

    if not html:
        if not final_url:
            raise HTTPException(status_code=400, detail="sample_html or sample_url is required")
        crawler = BrowserCrawler() if site.crawl_mode == 2 else HttpCrawler()
        result = crawler.fetch(final_url)
        html = result.content_html or ""
        final_url = result.url
        status_code = result.status_code

    detail_preview = extract_detail_fields(html, rule)
    links = extract_detail_links(final_url, html, rule)
    return success(
        {
            "ruleId": rule_id,
            "siteId": rule.site_id,
            "sampleUrl": final_url,
            "responseStatusCode": status_code,
            "sampleHtmlProvided": bool(payload.sample_html),
            "detailPreview": detail_preview,
            "linkCount": len(links),
            "linkPreview": links[:20],
        }
    )


@router.get("/sites/{site_id}/request-config")
def get_request_config(site_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    config = db.scalar(select(SiteRequestConfig).where(SiteRequestConfig.site_id == site_id))
    if config is None:
        return success({"siteId": site_id})
    return success(
        {
            "siteId": site_id,
            "headersJson": config.headers_json,
            "cookiesJson": config.cookies_json,
            "userAgent": config.user_agent,
            "proxyEnabled": config.proxy_enabled,
            "retryTimes": config.retry_times,
            "timeoutMs": config.timeout_ms,
        }
    )


@router.put("/sites/{site_id}/request-config")
def update_request_config(
    site_id: int,
    payload: RequestConfigUpdate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    config = db.scalar(select(SiteRequestConfig).where(SiteRequestConfig.site_id == site_id))
    if config is None:
        config = SiteRequestConfig(site_id=site_id, **payload.model_dump())
    else:
        for key, value in payload.model_dump().items():
            setattr(config, key, value)
    db.add(config)
    db.commit()
    return success({"siteId": site_id, **payload.model_dump()}, message="request config updated")
