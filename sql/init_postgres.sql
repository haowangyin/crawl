CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nickname VARCHAR(64),
    email VARCHAR(128),
    phone VARCHAR(32),
    status SMALLINT NOT NULL DEFAULT 1,
    last_login_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS roles (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(64) NOT NULL UNIQUE,
    description VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS permissions (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(128) NOT NULL UNIQUE,
    name VARCHAR(64) NOT NULL,
    module VARCHAR(64) NOT NULL,
    description VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_roles (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id),
    role_id BIGINT NOT NULL REFERENCES roles(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_user_role UNIQUE (user_id, role_id)
);

CREATE TABLE IF NOT EXISTS role_permissions (
    id BIGSERIAL PRIMARY KEY,
    role_id BIGINT NOT NULL REFERENCES roles(id),
    permission_id BIGINT NOT NULL REFERENCES permissions(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_role_permission UNIQUE (role_id, permission_id)
);

CREATE TABLE IF NOT EXISTS sites (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    code VARCHAR(64) NOT NULL UNIQUE,
    base_url VARCHAR(512) NOT NULL,
    domain VARCHAR(128) NOT NULL,
    category VARCHAR(64),
    status SMALLINT NOT NULL DEFAULT 1,
    crawl_mode SMALLINT NOT NULL DEFAULT 1,
    charset VARCHAR(32),
    remark VARCHAR(255),
    created_by BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS site_rules (
    id BIGSERIAL PRIMARY KEY,
    site_id BIGINT NOT NULL REFERENCES sites(id),
    rule_name VARCHAR(128) NOT NULL,
    list_url VARCHAR(512),
    list_selector TEXT,
    detail_selector TEXT,
    title_selector VARCHAR(255),
    content_selector VARCHAR(255),
    author_selector VARCHAR(255),
    publish_time_selector VARCHAR(255),
    next_page_selector VARCHAR(255),
    extract_type VARCHAR(16) NOT NULL DEFAULT 'css',
    is_pagination BOOLEAN NOT NULL DEFAULT FALSE,
    max_depth INT NOT NULL DEFAULT 1,
    status SMALLINT NOT NULL DEFAULT 1,
    version INT NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS site_request_configs (
    id BIGSERIAL PRIMARY KEY,
    site_id BIGINT NOT NULL UNIQUE REFERENCES sites(id),
    headers_json JSONB,
    cookies_json JSONB,
    user_agent VARCHAR(255),
    proxy_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    timeout_ms INT,
    retry_times INT,
    sleep_min_ms INT,
    sleep_max_ms INT,
    rate_limit_per_minute INT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crawl_jobs (
    id BIGSERIAL PRIMARY KEY,
    job_name VARCHAR(128) NOT NULL,
    job_type VARCHAR(32) NOT NULL,
    site_id BIGINT NOT NULL REFERENCES sites(id),
    rule_id BIGINT NOT NULL REFERENCES site_rules(id),
    cron_expr VARCHAR(64),
    priority INT NOT NULL DEFAULT 5,
    status VARCHAR(32) NOT NULL DEFAULT 'ready',
    last_run_at TIMESTAMP,
    next_run_at TIMESTAMP,
    created_by BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crawl_tasks (
    id BIGSERIAL PRIMARY KEY,
    job_id BIGINT NOT NULL REFERENCES crawl_jobs(id),
    site_id BIGINT NOT NULL REFERENCES sites(id),
    rule_id BIGINT NOT NULL REFERENCES site_rules(id),
    task_no VARCHAR(64) NOT NULL UNIQUE,
    task_type VARCHAR(32) NOT NULL,
    seed_url VARCHAR(1024),
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    priority INT NOT NULL DEFAULT 5,
    retry_count INT NOT NULL DEFAULT 0,
    max_retry_count INT NOT NULL DEFAULT 3,
    worker_name VARCHAR(128),
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crawl_task_details (
    id BIGSERIAL PRIMARY KEY,
    task_id BIGINT NOT NULL REFERENCES crawl_tasks(id),
    request_url VARCHAR(1024) NOT NULL,
    request_method VARCHAR(16),
    request_headers_json JSONB,
    response_status_code INT,
    response_time_ms INT,
    redirect_url VARCHAR(1024),
    raw_file_path VARCHAR(512),
    snapshot_file_path VARCHAR(512),
    fingerprint VARCHAR(128),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crawl_task_logs (
    id BIGSERIAL PRIMARY KEY,
    task_id BIGINT NOT NULL REFERENCES crawl_tasks(id),
    log_level VARCHAR(16) NOT NULL,
    message TEXT NOT NULL,
    logged_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw_contents (
    id BIGSERIAL PRIMARY KEY,
    site_id BIGINT NOT NULL REFERENCES sites(id),
    task_id BIGINT NOT NULL REFERENCES crawl_tasks(id),
    url VARCHAR(1024) NOT NULL,
    content_type VARCHAR(64),
    storage_path VARCHAR(512) NOT NULL,
    content_hash VARCHAR(128),
    fetched_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS parsed_contents (
    id BIGSERIAL PRIMARY KEY,
    site_id BIGINT NOT NULL REFERENCES sites(id),
    task_id BIGINT NOT NULL REFERENCES crawl_tasks(id),
    url VARCHAR(1024) NOT NULL,
    title VARCHAR(512),
    author VARCHAR(255),
    publish_time TIMESTAMP,
    summary TEXT,
    content_text TEXT,
    content_html TEXT,
    keywords TEXT,
    category VARCHAR(128),
    language VARCHAR(32),
    source_id VARCHAR(128),
    content_hash VARCHAR(128),
    dedup_status SMALLINT NOT NULL DEFAULT 0,
    parse_status SMALLINT NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS content_attachments (
    id BIGSERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL REFERENCES parsed_contents(id),
    file_name VARCHAR(255),
    file_type VARCHAR(64),
    file_url VARCHAR(512),
    storage_path VARCHAR(512),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS content_tags (
    id BIGSERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL REFERENCES parsed_contents(id),
    tag_name VARCHAR(64) NOT NULL,
    tag_type VARCHAR(32),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analysis_tasks (
    id BIGSERIAL PRIMARY KEY,
    task_name VARCHAR(128) NOT NULL,
    task_type VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL,
    target_type VARCHAR(32) NOT NULL,
    target_id BIGINT,
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    result_summary TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id BIGSERIAL PRIMARY KEY,
    analysis_task_id BIGINT NOT NULL REFERENCES analysis_tasks(id),
    content_id BIGINT NOT NULL REFERENCES parsed_contents(id),
    sentiment VARCHAR(32),
    score NUMERIC(10, 4),
    topics_json JSONB,
    entities_json JSONB,
    keywords_json JSONB,
    summary_text TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS report_definitions (
    id BIGSERIAL PRIMARY KEY,
    report_name VARCHAR(128) NOT NULL,
    report_type VARCHAR(64) NOT NULL,
    config_json JSONB,
    created_by BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS report_instances (
    id BIGSERIAL PRIMARY KEY,
    report_id BIGINT NOT NULL REFERENCES report_definitions(id),
    report_date DATE,
    status VARCHAR(32) NOT NULL,
    result_json JSONB,
    file_path VARCHAR(512),
    generated_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS operation_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(id),
    module VARCHAR(64),
    action VARCHAR(64),
    target_type VARCHAR(64),
    target_id BIGINT,
    request_uri VARCHAR(512),
    request_method VARCHAR(16),
    request_ip VARCHAR(64),
    request_params_json JSONB,
    result_code VARCHAR(32),
    result_message VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS login_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(id),
    username VARCHAR(64),
    login_ip VARCHAR(64),
    login_location VARCHAR(128),
    device_info VARCHAR(255),
    status SMALLINT,
    message VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS system_configs (
    id BIGSERIAL PRIMARY KEY,
    config_key VARCHAR(128) NOT NULL UNIQUE,
    config_value TEXT,
    config_group VARCHAR(64),
    remark VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_sites_code ON sites(code);
CREATE INDEX IF NOT EXISTS idx_site_rules_site_status ON site_rules(site_id, status);
CREATE INDEX IF NOT EXISTS idx_crawl_jobs_site_status_next_run ON crawl_jobs(site_id, status, next_run_at);
CREATE INDEX IF NOT EXISTS idx_crawl_tasks_job_status_created_at ON crawl_tasks(job_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_crawl_tasks_task_no ON crawl_tasks(task_no);
CREATE INDEX IF NOT EXISTS idx_parsed_contents_site_publish_time ON parsed_contents(site_id, publish_time DESC);
CREATE INDEX IF NOT EXISTS idx_parsed_contents_url ON parsed_contents(url);
CREATE INDEX IF NOT EXISTS idx_parsed_contents_content_hash ON parsed_contents(content_hash);
CREATE INDEX IF NOT EXISTS idx_analysis_results_content_id ON analysis_results(content_id);
CREATE INDEX IF NOT EXISTS idx_operation_logs_user_created_at ON operation_logs(user_id, created_at DESC);
