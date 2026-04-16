from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.crawl import CrawlJob
from app.models.site import Site, SiteRule
from app.models.user import User


def seed_demo_data() -> None:
    db: Session = SessionLocal()
    try:
        admin = db.scalar(select(User).where(User.username == "admin"))
        if admin is None:
            raise RuntimeError("Admin user is required before seeding demo data")

        site = db.scalar(select(Site).where(Site.code == "quotes_demo"))
        if site is None:
            site = Site(
                name="Quotes Demo",
                code="quotes_demo",
                base_url="https://quotes.toscrape.com/",
                domain="quotes.toscrape.com",
                category="demo",
                status=1,
                crawl_mode=1,
                created_by=admin.id,
            )
            db.add(site)
            db.flush()

        rule = db.scalar(select(SiteRule).where(SiteRule.site_id == site.id, SiteRule.rule_name == "quotes-list-detail"))
        if rule is None:
            rule = SiteRule(
                site_id=site.id,
                rule_name="quotes-list-detail",
                list_url="https://quotes.toscrape.com/",
                list_selector=".quote a",
                title_selector="title",
                content_selector=".quote",
                author_selector=".author",
                publish_time_selector=None,
                next_page_selector=".next a",
                extract_type="css",
                is_pagination=True,
                max_depth=2,
                status=1,
                version=1,
            )
            db.add(rule)
            db.flush()

        for job_name, job_type in [
            ("Quotes Manual Crawl", "manual"),
            ("Quotes Increment Crawl", "increment"),
        ]:
            exists = db.scalar(select(CrawlJob).where(CrawlJob.site_id == site.id, CrawlJob.job_name == job_name))
            if exists is None:
                db.add(
                    CrawlJob(
                        job_name=job_name,
                        job_type=job_type,
                        site_id=site.id,
                        rule_id=rule.id,
                        cron_expr=None,
                        priority=5,
                        status="ready",
                        created_by=admin.id,
                    )
                )

        db.commit()
    finally:
        db.close()
