const app = document.getElementById("app");
const API_BASE = "/api/v1";
const state = {
  token: localStorage.getItem("cas_token") || "",
  user: JSON.parse(localStorage.getItem("cas_user") || "null"),
  route: "dashboard",
  dashboard: null,
  sites: [],
  rules: [],
  jobs: [],
  tasks: [],
  contents: [],
  contentsPage: 1,
  contentsPageSize: 10,
  contentsTotal: 0,
  contentFilters: {
    keyword: "",
    siteId: "",
  },
  contentDetail: null,
  taskDetail: null,
  taskLogs: [],
  rawPreview: "",
  requestConfig: null,
  pollEnabled: false,
  pollHandle: null,
  message: "",
  messageType: "success",
  error: "",
  loading: false,
};

function setToken(token, user) {
  state.token = token;
  state.user = user;
  localStorage.setItem("cas_token", token);
  localStorage.setItem("cas_user", JSON.stringify(user));
}

function clearToken() {
  state.token = "";
  state.user = null;
  localStorage.removeItem("cas_token");
  localStorage.removeItem("cas_user");
  stopTaskPolling();
}

async function apiFetch(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  const response = await fetch(path, { ...options, headers });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || data.message || "Request failed");
  }
  return data;
}

async function navigateTo(route) {
  state.route = route;
  if (state.route === "dashboard") await loadDashboard();
  if (state.route === "sites") {
    await loadSites();
    await loadRules();
  }
  if (state.route === "tasks") {
    await loadJobs();
    await loadTasks();
  }
  if (state.route === "contents") {
    await loadContents();
  }
  render();
}

function render() {
  if (!state.token) {
    renderLogin();
    return;
  }
  renderDashboardShell();
}

function renderLogin() {
  app.innerHTML = `
    <div class="shell login-screen">
      <div class="login-card">
        <div class="eyebrow">Crawler Admin</div>
        <h1 class="login-title">登录后台系统</h1>
        <p class="login-subtitle">先用默认管理员账号体验整套采集、分析与后台管理流程。</p>
        <form id="login-form" class="form-grid">
          <label class="field">
            <span>用户名</span>
            <input name="username" value="admin" autocomplete="username" required />
          </label>
          <label class="field">
            <span>密码</span>
            <input name="password" type="password" value="admin123" autocomplete="current-password" required />
          </label>
          <button class="button button-primary" type="submit">登录系统</button>
        </form>
        <div class="hint">默认账号：admin / admin123</div>
        ${state.error ? `<div class="error">${state.error}</div>` : ""}
      </div>
    </div>
  `;
  document.getElementById("login-form").addEventListener("submit", onLogin);
}

function renderDashboardShell() {
  app.innerHTML = `
    <div class="dashboard">
      <aside class="sidebar">
        <div class="brand">
          <div class="eyebrow">Control Panel</div>
          <h1>Crawler Admin</h1>
          <p>${state.user?.username || "admin"} 正在管理采集与分析系统</p>
        </div>
        <nav class="nav">
          ${navButton("dashboard", "仪表盘")}
          ${navButton("sites", "站点与规则")}
          ${navButton("tasks", "作业与任务")}
          ${navButton("contents", "内容列表")}
          ${navButton("raw", "原始预览")}
        </nav>
      </aside>
      <main class="main">
        <div class="topbar">
          <div>
            <div class="eyebrow">System Console</div>
            <h2 class="page-title">${pageTitle()}</h2>
            <p class="page-subtitle">${pageSubtitle()}</p>
          </div>
          <div class="topbar-actions">
            <div class="chip">环境：dev</div>
            <button class="button button-secondary" id="logout-btn">退出登录</button>
          </div>
        </div>
        <section id="page-content">${renderPageContent()}</section>
      </main>
    </div>
  `;

  document.querySelectorAll("[data-route]").forEach((button) => {
    button.addEventListener("click", async (event) => navigateTo(event.currentTarget.dataset.route));
  });

  document.querySelectorAll(".quick-nav-btn").forEach((button) => {
    button.addEventListener("click", async (event) => navigateTo(event.currentTarget.dataset.routeTarget));
  });

  document.getElementById("logout-btn").addEventListener("click", () => {
    clearToken();
    render();
  });

  bindPageEvents();
}

function navButton(route, label) {
  return `<button class="button ${state.route === route ? "active" : ""}" data-route="${route}">${label}</button>`;
}

function pageTitle() {
  return {
    dashboard: "系统概览",
    sites: "站点管理",
    tasks: "任务管理",
    contents: "内容列表",
    raw: "原始页面预览",
  }[state.route];
}

function pageSubtitle() {
  return {
    dashboard: "查看当前用户、站点、任务与分析整体状态。",
    sites: "创建站点、配置规则，并直接做规则测试。",
    tasks: "创建采集作业、触发执行，并查看任务状态。",
    contents: "浏览采集后的结构化内容，支持搜索、详情和原始页联动。",
    raw: "按内容 ID 或任务 ID 查看对象存储中的原始 HTML。",
  }[state.route];
}

function renderPageContent() {
  if (state.route === "dashboard") return renderDashboardPage();
  if (state.route === "sites") return renderSitesPage();
  if (state.route === "tasks") return renderTasksPage();
  if (state.route === "contents") return renderContentsPage();
  return renderRawPage();
}

function renderDashboardPage() {
  if (!state.dashboard) {
    return `<div class="panel"><div class="loading">正在加载仪表盘数据...</div></div>`;
  }
  const metrics = [
    ["用户数", state.dashboard.userCount],
    ["站点数", state.dashboard.siteCount],
    ["作业数", state.dashboard.jobCount],
    ["今日任务", state.dashboard.todayTaskCount],
    ["失败任务", state.dashboard.failedTaskCount],
    ["内容数", state.dashboard.contentCount],
  ];
  return `
    <div class="card-grid">
      ${metrics
        .map(
          ([label, value]) => `
            <article class="metric-card">
              <span>${label}</span>
              <strong>${value ?? 0}</strong>
            </article>
          `
        )
        .join("")}
    </div>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">系统提示</h3>
      </div>
      <div class="empty">当前后台已接入登录、站点、任务、分析、对象存储预览等基础能力。你可以继续通过 Swagger 或这里的页面联调接口。</div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">快速开始</h3>
      </div>
      <div class="quick-start">
        ${quickStep("站点与规则", "先创建站点，作为规则和作业的基础。", "sites")}
        ${quickStep("规则测试", "在站点页创建规则，并验证选择器是否能提取到链接和正文。", "sites")}
        ${quickStep("作业与任务", "创建一个 manual 作业，用来跑第一次联调。", "tasks")}
        ${quickStep("运行任务", "点击作业列表里的运行，生成采集任务。", "tasks")}
        ${quickStep("任务排查", "查看详情、日志、原文，确认采集链路正常。", "tasks")}
        ${quickStep("内容列表", "查看结构化网页内容是否已经入库。", "contents")}
      </div>
    </section>
  `;
}

function quickStep(title, text, route) {
  return `
    <div class="quick-step">
      <div>
        <strong>${title}</strong>
        <div class="quick-step-text">${text}</div>
      </div>
      <button class="button button-secondary quick-nav-btn" data-route-target="${route}">前往</button>
    </div>
  `;
}

function renderSitesPage() {
  return `
    ${renderFlash()}
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">新建站点</h3>
      </div>
      <form id="site-form" class="toolbar">
        <input name="name" placeholder="站点名称" required />
        <input name="code" placeholder="站点编码，如 news_demo" required />
        <input name="base_url" placeholder="基础 URL，如 https://example.com" required />
        <input name="domain" placeholder="域名，如 example.com" required />
        <input name="category" placeholder="分类，如 news" />
        <select name="crawl_mode">
          <option value="1">HTTP 抓取</option>
          <option value="2">浏览器抓取</option>
        </select>
        <button class="button button-primary" type="submit">创建站点</button>
      </form>
      <div class="example-box">
        <strong>填写示例：</strong><br />
        站点名称：<code>Quotes Demo</code><br />
        站点编码：<code>quotes_demo</code><br />
        基础 URL：<code>https://quotes.toscrape.com/</code><br />
        域名：<code>quotes.toscrape.com</code><br />
        分类：<code>demo</code><br />
        抓取方式：<code>HTTP 抓取</code><br />
        <br />
        <strong>填写规则：</strong><br />
        站点编码建议只用小写字母、数字、下划线，例如 <code>tech_news_01</code><br />
        基础 URL 请带上 <code>https://</code><br />
        域名只填主机名，不要带协议和路径
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">站点列表</h3>
        <button class="button button-secondary" id="refresh-sites">刷新</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>名称</th>
              <th>编码</th>
              <th>域名</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            ${
              state.sites.length
                ? state.sites
                    .map(
                      (site) => `
                        <tr>
                          <td>${site.id}</td>
                          <td>${site.name}</td>
                          <td>${site.code}</td>
                          <td>${site.domain || "-"}</td>
                          <td><span class="status">${site.status}</span></td>
                          <td>
                            <button class="button button-secondary site-edit-btn" data-site-id="${site.id}">编辑</button>
                            <button class="button button-secondary site-config-btn" data-site-id="${site.id}">请求配置</button>
                            <button class="button button-secondary site-delete-btn" data-site-id="${site.id}">删除</button>
                          </td>
                        </tr>
                      `
                    )
                    .join("")
                : `<tr><td colspan="6" class="empty">还没有站点数据。你可以先通过 Swagger 创建一个测试站点。</td></tr>`
            }
          </tbody>
        </table>
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">新建规则</h3>
      </div>
      <form id="rule-form" class="toolbar">
        <select name="site_id" required>
          <option value="">选择站点</option>
          ${state.sites.map((site) => `<option value="${site.id}">${site.name}</option>`).join("")}
        </select>
        <input name="rule_name" placeholder="规则名称" required />
        <input name="list_url" placeholder="列表入口 URL" />
        <input name="list_selector" placeholder="列表链接 CSS，如 .list a" />
        <input name="title_selector" placeholder="标题 CSS，如 h1.title" />
        <input name="content_selector" placeholder="正文 CSS，如 .article" />
        <input name="author_selector" placeholder="作者 CSS" />
        <input name="publish_time_selector" placeholder="时间 CSS" />
        <input name="next_page_selector" placeholder="下一页 CSS，如 .next" />
        <select name="is_pagination">
          <option value="false">单页</option>
          <option value="true">分页</option>
        </select>
        <input name="max_depth" placeholder="最大页数" value="1" />
        <button class="button button-primary" type="submit">创建规则</button>
      </form>
      <div class="example-box">
        <strong>填写示例：</strong><br />
        规则名称：<code>quotes-list-detail</code><br />
        列表入口 URL：<code>https://quotes.toscrape.com/</code><br />
        列表链接 CSS：<code>.quote a</code><br />
        标题 CSS：<code>title</code><br />
        正文 CSS：<code>.quote</code><br />
        作者 CSS：<code>.author</code><br />
        时间 CSS：留空即可<br />
        下一页 CSS：<code>.next a</code><br />
        是否分页：<code>分页</code><br />
        最大页数：<code>2</code><br />
        <br />
        <strong>字段说明：</strong><br />
        列表链接 CSS：用于从列表页提取详情页链接<br />
        正文 CSS：用于从详情页提取主要内容区域<br />
        下一页 CSS：只有分页站点才需要填写<br />
        如果先做测试，可以优先填写 <code>列表入口 URL</code>、<code>列表链接 CSS</code>、<code>正文 CSS</code>
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">规则测试</h3>
      </div>
      <form id="rule-test-form" class="toolbar">
        <select name="rule_id" required>
          <option value="">选择规则</option>
          ${state.rules.map((rule) => `<option value="${rule.id}">${rule.ruleName || rule.rule_name || `规则 ${rule.id}`}</option>`).join("")}
        </select>
        <input name="sample_url" placeholder="测试 URL，可选" />
        <button class="button button-secondary" type="submit">测试规则</button>
      </form>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">规则列表</h3>
        <button class="button button-secondary" id="refresh-rules">刷新</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>站点ID</th>
              <th>规则名称</th>
              <th>提取方式</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            ${
              state.rules.length
                ? state.rules
                    .map(
                      (rule) => `
                        <tr>
                          <td>${rule.id}</td>
                          <td>${rule.siteId ?? rule.site_id}</td>
                          <td>${rule.ruleName || rule.rule_name}</td>
                          <td>${rule.extractType || rule.extract_type}</td>
                          <td>
                            <button class="button button-secondary rule-edit-btn" data-rule-id="${rule.id}">编辑</button>
                            <button class="button button-secondary rule-delete-btn" data-rule-id="${rule.id}">删除</button>
                          </td>
                        </tr>
                      `
                    )
                    .join("")
                : `<tr><td colspan="5" class="empty">还没有规则数据。先创建一个站点和规则。</td></tr>`
            }
          </tbody>
        </table>
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">请求配置</h3>
      </div>
      ${
        state.requestConfig
          ? `
            <form id="request-config-form" class="toolbar">
              <input type="hidden" name="site_id" value="${state.requestConfig.siteId}" />
              <input name="user_agent" placeholder="User-Agent" value="${state.requestConfig.userAgent || ""}" />
              <input name="timeout_ms" placeholder="超时毫秒" value="${state.requestConfig.timeoutMs || ""}" />
              <input name="retry_times" placeholder="重试次数" value="${state.requestConfig.retryTimes || ""}" />
              <select name="proxy_enabled">
                <option value="false" ${state.requestConfig.proxyEnabled ? "" : "selected"}>不启用代理</option>
                <option value="true" ${state.requestConfig.proxyEnabled ? "selected" : ""}>启用代理</option>
              </select>
              <button class="button button-primary" type="submit">保存请求配置</button>
            </form>
          `
          : `<div class="empty">点击站点列表里的“请求配置”后，这里会加载对应站点的请求参数。</div>`
      }
    </section>
  `;
}

function renderTasksPage() {
  return `
    ${renderFlash()}
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">新建作业</h3>
      </div>
      <form id="job-form" class="toolbar">
        <input name="job_name" placeholder="作业名称" required />
        <select name="job_type">
          <option value="manual">manual</option>
          <option value="schedule">schedule</option>
          <option value="increment">increment</option>
          <option value="full">full</option>
        </select>
        <select name="site_id" required>
          <option value="">选择站点</option>
          ${state.sites.map((site) => `<option value="${site.id}">${site.name}</option>`).join("")}
        </select>
        <select name="rule_id" id="job-rule-select" required>
          <option value="">选择规则</option>
          ${renderRuleOptions()}
        </select>
        <input name="cron_expr" placeholder="Cron，可选" />
        <input name="priority" placeholder="优先级" value="5" />
        <button class="button button-primary" type="submit">创建作业</button>
      </form>
      <div class="example-box">
        <strong>填写示例：</strong><br />
        作业名称：<code>Quotes Manual Crawl</code><br />
        作业类型：<code>manual</code><br />
        站点：选择 <code>Quotes Demo</code><br />
        规则：选择 <code>quotes-list-detail</code><br />
        Cron：手动任务可留空；定时任务可填如 <code>0 0 * * * *</code><br />
        优先级：<code>5</code><br />
        <br />
        <strong>作业类型说明：</strong><br />
        <code>manual</code>：手动点击运行，适合测试<br />
        <code>increment</code>：增量抓取，会跳过已采过的 URL<br />
        <code>full</code>：全量抓取，适合重跑<br />
        <code>schedule</code>：定时抓取，通常需要配合 Cron 表达式<br />
        <br />
        <strong>建议：</strong><br />
        第一次联调先用 <code>manual</code>，等规则稳定后再切 <code>increment</code> 或 <code>schedule</code>
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">作业列表</h3>
        <button class="button button-secondary" id="refresh-jobs">刷新</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>作业名</th>
              <th>站点ID</th>
              <th>规则ID</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            ${
              state.jobs.length
                ? state.jobs
                    .map(
                      (job) => `
                        <tr>
                          <td>${job.id}</td>
                          <td>${job.jobName}</td>
                          <td>${job.siteId}</td>
                          <td>${job.ruleId}</td>
                          <td><span class="status">${job.status}</span></td>
                          <td>
                            <button class="button button-secondary run-job-btn" data-job-id="${job.id}">运行</button>
                            <button class="button button-secondary pause-job-btn" data-job-id="${job.id}">暂停</button>
                            <button class="button button-secondary resume-job-btn" data-job-id="${job.id}">恢复</button>
                            <button class="button button-secondary delete-job-btn" data-job-id="${job.id}">删除</button>
                          </td>
                        </tr>
                      `
                    )
                    .join("")
                : `<tr><td colspan="6" class="empty">还没有作业数据。先创建作业。</td></tr>`
            }
          </tbody>
        </table>
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">任务列表</h3>
        <div class="topbar-actions">
          <button class="button button-secondary" id="refresh-tasks">刷新</button>
          <button class="button button-secondary" id="toggle-task-poll">${state.pollEnabled ? "关闭自动刷新" : "开启自动刷新"}</button>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>任务号</th>
              <th>作业ID</th>
              <th>站点ID</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            ${
              state.tasks.length
                ? state.tasks
                    .map(
                      (task) => `
                        <tr>
                          <td>${task.id}</td>
                          <td>${task.taskNo}</td>
                          <td>${task.jobId}</td>
                          <td>${task.siteId}</td>
                          <td><span class="status ${task.status === "failed" ? "failed" : ""}">${task.status}</span></td>
                          <td>
                            <button class="button button-secondary task-detail-btn" data-task-id="${task.id}">详情</button>
                            <button class="button button-secondary task-log-btn" data-task-id="${task.id}">日志</button>
                            <button class="button button-secondary task-raw-btn" data-task-id="${task.id}">原文</button>
                            <button class="button button-secondary task-retry-btn" data-task-id="${task.id}">重试</button>
                          </td>
                        </tr>
                      `
                    )
                    .join("")
                : `<tr><td colspan="6" class="empty">还没有任务数据。创建站点和作业后就可以在这里看到采集任务。</td></tr>`
            }
          </tbody>
        </table>
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">任务详情</h3>
      </div>
      ${
        state.taskDetail
          ? `
            <div class="table-wrap">
              <table>
                <tbody>
                  <tr><th>ID</th><td>${state.taskDetail.id}</td></tr>
                  <tr><th>任务号</th><td>${state.taskDetail.taskNo || "-"}</td></tr>
                  <tr><th>状态</th><td>${state.taskDetail.status || "-"}</td></tr>
                  <tr><th>错误信息</th><td>${state.taskDetail.errorMessage || "-"}</td></tr>
                </tbody>
              </table>
            </div>
          `
          : `<div class="empty">点击任务列表里的“详情”后，这里会显示任务基本信息。</div>`
      }
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">任务日志</h3>
      </div>
      ${
        state.taskLogs.length
          ? `
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>级别</th>
                    <th>内容</th>
                    <th>时间</th>
                  </tr>
                </thead>
                <tbody>
                  ${state.taskLogs
                    .map(
                      (log) => `
                        <tr>
                          <td>${log.logLevel}</td>
                          <td>${log.message}</td>
                          <td>${log.loggedAt || "-"}</td>
                        </tr>
                      `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
          `
          : `<div class="empty">点击任务列表里的“日志”后，这里会显示任务运行日志。</div>`
      }
    </section>
  `;
}

function renderRawPage() {
  return `
    ${renderFlash()}
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">原始 HTML 查看</h3>
      </div>
      <div class="toolbar">
        <input id="raw-content-id" placeholder="内容 ID，例如 1" />
        <button class="button button-primary" id="load-content-raw">按内容查看</button>
        <input id="raw-task-id" placeholder="任务 ID，例如 1" />
        <button class="button button-secondary" id="load-task-raw">按任务查看</button>
      </div>
      ${
        state.rawPreview
          ? `<pre class="code-block">${escapeHtml(state.rawPreview)}</pre>`
          : `<div class="empty">输入内容 ID 或任务 ID 后，这里会显示对象存储中的原始 HTML。</div>`
      }
    </section>
  `;
}

function renderContentsPage() {
  const totalPages = Math.max(1, Math.ceil((state.contentsTotal || 0) / state.contentsPageSize));
  return `
    ${renderFlash()}
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">内容搜索</h3>
      </div>
      <form id="content-search-form" class="toolbar">
        <select name="site_id">
          <option value="">全部站点</option>
          ${state.sites.map((site) => `<option value="${site.id}" ${String(state.contentFilters.siteId) === String(site.id) ? "selected" : ""}>${site.name}</option>`).join("")}
        </select>
        <input name="keyword" placeholder="输入标题关键词" value="${state.contentFilters.keyword || ""}" />
        <button class="button button-primary" type="submit">搜索</button>
        <button class="button button-secondary" type="button" id="refresh-contents">刷新</button>
      </form>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">内容列表</h3>
        <div class="chip">共 ${state.contentsTotal} 条</div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>站点ID</th>
              <th>标题</th>
              <th>解析状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            ${
              state.contents.length
                ? state.contents
                    .map(
                      (content) => `
                        <tr>
                          <td>${content.id}</td>
                          <td>${content.siteId}</td>
                          <td>${content.title || "-"}</td>
                          <td><span class="status">${content.parseStatus}</span></td>
                          <td>
                            <button class="button button-secondary content-detail-btn" data-content-id="${content.id}">详情</button>
                            <button class="button button-secondary content-raw-btn" data-content-id="${content.id}">原文</button>
                          </td>
                        </tr>
                      `
                    )
                    .join("")
                : `<tr><td colspan="5" class="empty">还没有内容数据。先运行采集作业，成功后这里会显示结果。</td></tr>`
            }
          </tbody>
        </table>
      </div>
      <div class="topbar-actions" style="margin-top:16px;">
        <button class="button button-secondary" id="contents-prev-page" ${state.contentsPage <= 1 ? "disabled" : ""}>上一页</button>
        <div class="chip">第 ${state.contentsPage} / ${totalPages} 页</div>
        <button class="button button-secondary" id="contents-next-page" ${state.contentsPage >= totalPages ? "disabled" : ""}>下一页</button>
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <h3 class="panel-title">内容详情</h3>
      </div>
      ${
        state.contentDetail
          ? `
            <div class="table-wrap">
              <table>
                <tbody>
                  <tr><th>ID</th><td>${state.contentDetail.id}</td></tr>
                  <tr><th>站点ID</th><td>${state.contentDetail.siteId || "-"}</td></tr>
                  <tr><th>标题</th><td>${state.contentDetail.title || "-"}</td></tr>
                  <tr><th>摘要</th><td>${state.contentDetail.summary || "-"}</td></tr>
                  <tr><th>正文</th><td>${state.contentDetail.contentText || "-"}</td></tr>
                </tbody>
              </table>
            </div>
          `
          : `<div class="empty">点击内容列表里的“详情”后，这里会显示结构化内容。</div>`
      }
    </section>
  `;
}

function renderFlash() {
  if (!state.message) return "";
  return `<section class="panel"><div class="flash ${state.messageType}">${state.message}</div></section>`;
}

function renderRuleOptions(siteId = "") {
  const filtered = siteId ? state.rules.filter((rule) => String(rule.siteId ?? rule.site_id) === String(siteId)) : state.rules;
  return filtered.map((rule) => `<option value="${rule.id}">${rule.ruleName || rule.rule_name}</option>`).join("");
}

function bindPageEvents() {
  const refreshSites = document.getElementById("refresh-sites");
  if (refreshSites) refreshSites.addEventListener("click", loadSitesAndRender);

  const refreshRules = document.getElementById("refresh-rules");
  if (refreshRules) refreshRules.addEventListener("click", loadRulesAndRender);

  const refreshTasks = document.getElementById("refresh-tasks");
  if (refreshTasks) refreshTasks.addEventListener("click", loadTasksAndRender);

  const toggleTaskPoll = document.getElementById("toggle-task-poll");
  if (toggleTaskPoll) {
    toggleTaskPoll.addEventListener("click", () => {
      if (state.pollEnabled) {
        stopTaskPolling();
        state.message = "任务自动刷新已关闭。";
      } else {
        startTaskPolling();
        state.message = "任务自动刷新已开启。";
      }
      state.messageType = "success";
      render();
    });
  }

  const refreshJobs = document.getElementById("refresh-jobs");
  if (refreshJobs) refreshJobs.addEventListener("click", loadJobsAndRender);

  const refreshContents = document.getElementById("refresh-contents");
  if (refreshContents) {
    refreshContents.addEventListener("click", async () => {
      await loadContents();
      render();
    });
  }

  const prevContentsPage = document.getElementById("contents-prev-page");
  if (prevContentsPage) {
    prevContentsPage.addEventListener("click", async () => {
      if (state.contentsPage <= 1) return;
      state.contentsPage -= 1;
      await loadContents();
      render();
    });
  }

  const nextContentsPage = document.getElementById("contents-next-page");
  if (nextContentsPage) {
    nextContentsPage.addEventListener("click", async () => {
      const totalPages = Math.max(1, Math.ceil((state.contentsTotal || 0) / state.contentsPageSize));
      if (state.contentsPage >= totalPages) return;
      state.contentsPage += 1;
      await loadContents();
      render();
    });
  }

  const siteForm = document.getElementById("site-form");
  if (siteForm) siteForm.addEventListener("submit", onCreateSite);

  const requestConfigForm = document.getElementById("request-config-form");
  if (requestConfigForm) requestConfigForm.addEventListener("submit", onSaveRequestConfig);

  const ruleForm = document.getElementById("rule-form");
  if (ruleForm) ruleForm.addEventListener("submit", onCreateRule);

  const ruleTestForm = document.getElementById("rule-test-form");
  if (ruleTestForm) ruleTestForm.addEventListener("submit", onTestRule);

  const jobForm = document.getElementById("job-form");
  if (jobForm) jobForm.addEventListener("submit", onCreateJob);

  const contentSearchForm = document.getElementById("content-search-form");
  if (contentSearchForm) contentSearchForm.addEventListener("submit", onSearchContents);

  const jobSiteSelect = document.querySelector('#job-form select[name="site_id"]');
  if (jobSiteSelect) {
    jobSiteSelect.addEventListener("change", (event) => {
      const ruleSelect = document.getElementById("job-rule-select");
      if (!ruleSelect) return;
      ruleSelect.innerHTML = `<option value="">选择规则</option>${renderRuleOptions(event.currentTarget.value)}`;
    });
  }

  document.querySelectorAll(".run-job-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const jobId = event.currentTarget.dataset.jobId;
      try {
        await apiFetch(`${API_BASE}/crawl/jobs/${jobId}/run`, { method: "POST" });
        state.message = `作业 ${jobId} 已提交运行。`;
        state.messageType = "success";
        await Promise.all([loadJobs(), loadTasks()]);
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".pause-job-btn").forEach((button) => {
    button.addEventListener("click", async (event) => mutateJobStatus(event.currentTarget.dataset.jobId, "pause", "已暂停"));
  });

  document.querySelectorAll(".resume-job-btn").forEach((button) => {
    button.addEventListener("click", async (event) => mutateJobStatus(event.currentTarget.dataset.jobId, "resume", "已恢复"));
  });

  document.querySelectorAll(".delete-job-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const jobId = event.currentTarget.dataset.jobId;
      try {
        await apiFetch(`${API_BASE}/crawl/jobs/${jobId}`, { method: "DELETE" });
        state.message = `作业 ${jobId} 已删除。`;
        state.messageType = "success";
        await loadJobs();
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".site-config-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const siteId = event.currentTarget.dataset.siteId;
      try {
        const res = await apiFetch(`${API_BASE}/sites/${siteId}/request-config`);
        state.requestConfig = res.data;
        state.message = `站点 ${siteId} 请求配置已加载。`;
        state.messageType = "success";
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".site-delete-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const siteId = event.currentTarget.dataset.siteId;
      try {
        await apiFetch(`${API_BASE}/sites/${siteId}`, { method: "DELETE" });
        state.message = `站点 ${siteId} 已删除。`;
        state.messageType = "success";
        if (state.requestConfig?.siteId === Number(siteId)) state.requestConfig = null;
        await Promise.all([loadSites(), loadRules(), loadJobs()]);
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".site-edit-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const siteId = event.currentTarget.dataset.siteId;
      const site = state.sites.find((item) => String(item.id) === String(siteId));
      if (!site) return;
      const name = prompt("站点名称", site.name);
      if (!name) return;
      const domain = prompt("域名", site.domain || "");
      const baseUrl = prompt("基础URL", site.baseUrl || site.base_url || `https://${site.domain}`);
      try {
        await apiFetch(`${API_BASE}/sites/${siteId}`, {
          method: "PUT",
          body: JSON.stringify({
            name,
            code: site.code,
            base_url: baseUrl,
            domain,
            category: site.category || null,
            crawl_mode: Number(site.crawlMode || site.crawl_mode || 1),
            charset: site.charset || null,
            remark: site.remark || null,
          }),
        });
        state.message = `站点 ${siteId} 已更新。`;
        state.messageType = "success";
        await loadSites();
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".rule-delete-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const ruleId = event.currentTarget.dataset.ruleId;
      try {
        await apiFetch(`${API_BASE}/rules/${ruleId}`, { method: "DELETE" });
        state.message = `规则 ${ruleId} 已删除。`;
        state.messageType = "success";
        await Promise.all([loadRules(), loadJobs()]);
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".rule-edit-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const ruleId = event.currentTarget.dataset.ruleId;
      const rule = state.rules.find((item) => String(item.id) === String(ruleId));
      if (!rule) return;
      const ruleName = prompt("规则名称", rule.ruleName || rule.rule_name);
      if (!ruleName) return;
      const listSelector = prompt("列表选择器", rule.listSelector || rule.list_selector || "");
      const contentSelector = prompt("正文选择器", rule.contentSelector || rule.content_selector || "");
      try {
        await apiFetch(`${API_BASE}/rules/${ruleId}`, {
          method: "PUT",
          body: JSON.stringify({
            rule_name: ruleName,
            list_url: rule.listUrl || rule.list_url || null,
            list_selector: listSelector || null,
            detail_selector: rule.detailSelector || rule.detail_selector || null,
            title_selector: rule.titleSelector || rule.title_selector || null,
            content_selector: contentSelector || null,
            author_selector: rule.authorSelector || rule.author_selector || null,
            publish_time_selector: rule.publishTimeSelector || rule.publish_time_selector || null,
            next_page_selector: rule.nextPageSelector || rule.next_page_selector || null,
            extract_type: rule.extractType || rule.extract_type || "css",
            is_pagination: Boolean(rule.isPagination ?? rule.is_pagination),
            max_depth: Number(rule.maxDepth || rule.max_depth || 1),
          }),
        });
        state.message = `规则 ${ruleId} 已更新。`;
        state.messageType = "success";
        await Promise.all([loadRules(), loadJobs()]);
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".task-detail-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const taskId = event.currentTarget.dataset.taskId;
      try {
        const res = await apiFetch(`${API_BASE}/crawl/tasks/${taskId}`);
        state.taskDetail = res.data;
        state.message = `任务 ${taskId} 详情已加载。`;
        state.messageType = "success";
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".task-log-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const taskId = event.currentTarget.dataset.taskId;
      try {
        const res = await apiFetch(`${API_BASE}/crawl/tasks/${taskId}/logs`);
        state.taskLogs = res.data || [];
        state.message = `任务 ${taskId} 日志已加载。`;
        state.messageType = "success";
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".task-raw-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const taskId = event.currentTarget.dataset.taskId;
      try {
        const res = await apiFetch(`${API_BASE}/tasks/${taskId}/raw`);
        state.rawPreview = res.data.rawHtml || "";
        state.route = "raw";
        state.message = `任务 ${taskId} 原始 HTML 已加载。`;
        state.messageType = "success";
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".task-retry-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const taskId = event.currentTarget.dataset.taskId;
      try {
        await apiFetch(`${API_BASE}/crawl/tasks/${taskId}/retry`, { method: "POST" });
        state.message = `任务 ${taskId} 已重新提交。`;
        state.messageType = "success";
        await loadTasks();
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".content-detail-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const contentId = event.currentTarget.dataset.contentId;
      try {
        const res = await apiFetch(`${API_BASE}/contents/${contentId}`);
        state.contentDetail = res.data;
        state.message = `内容 ${contentId} 详情已加载。`;
        state.messageType = "success";
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  document.querySelectorAll(".content-raw-btn").forEach((button) => {
    button.addEventListener("click", async (event) => {
      const contentId = event.currentTarget.dataset.contentId;
      try {
        const res = await apiFetch(`${API_BASE}/contents/${contentId}/raw`);
        state.rawPreview = res.data.rawHtml || "";
        state.route = "raw";
        state.message = `内容 ${contentId} 原始 HTML 已加载。`;
        state.messageType = "success";
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  });

  const loadContentRaw = document.getElementById("load-content-raw");
  if (loadContentRaw) {
    loadContentRaw.addEventListener("click", async () => {
      const id = document.getElementById("raw-content-id").value.trim();
      if (!id) return;
      try {
        const res = await apiFetch(`${API_BASE}/contents/${id}/raw`);
        state.rawPreview = res.data.rawHtml || "";
        state.message = `内容 ${id} 的原始 HTML 已加载。`;
        state.messageType = "success";
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  }

  const loadTaskRaw = document.getElementById("load-task-raw");
  if (loadTaskRaw) {
    loadTaskRaw.addEventListener("click", async () => {
      const id = document.getElementById("raw-task-id").value.trim();
      if (!id) return;
      try {
        const res = await apiFetch(`${API_BASE}/tasks/${id}/raw`);
        state.rawPreview = res.data.rawHtml || "";
        state.message = `任务 ${id} 的原始 HTML 已加载。`;
        state.messageType = "success";
        render();
      } catch (error) {
        state.message = error.message;
        state.messageType = "error";
        render();
      }
    });
  }
}

async function onLogin(event) {
  event.preventDefault();
  state.error = "";
  const form = new FormData(event.currentTarget);
  try {
    const res = await apiFetch(`${API_BASE}/auth/login`, {
      method: "POST",
      body: JSON.stringify({
        username: form.get("username"),
        password: form.get("password"),
      }),
    });
    setToken(res.data.token, res.data.user);
    await bootApp();
  } catch (error) {
    state.error = error.message;
    render();
  }
}

async function loadDashboard() {
  const res = await apiFetch(`${API_BASE}/system/dashboard`);
  state.dashboard = res.data;
}

async function loadSites() {
  const res = await apiFetch(`${API_BASE}/sites`);
  state.sites = res.data.list || [];
}

async function loadRules() {
  const rules = [];
  for (const site of state.sites) {
    const res = await apiFetch(`${API_BASE}/sites/${site.id}/rules`);
    for (const rule of res.data || []) {
      rules.push(rule);
    }
  }
  state.rules = rules;
}

async function loadJobs() {
  const res = await apiFetch(`${API_BASE}/crawl/jobs`);
  state.jobs = res.data.list || [];
}

async function loadTasks() {
  const res = await apiFetch(`${API_BASE}/crawl/tasks`);
  state.tasks = res.data.list || [];
}

async function loadContents() {
  const params = new URLSearchParams();
  params.set("page", String(state.contentsPage));
  params.set("pageSize", String(state.contentsPageSize));
  if (state.contentFilters.keyword) params.set("keyword", state.contentFilters.keyword);
  if (state.contentFilters.siteId) params.set("siteId", state.contentFilters.siteId);
  const res = await apiFetch(`${API_BASE}/contents?${params.toString()}`);
  state.contents = res.data.list || [];
  state.contentsTotal = res.data.total || 0;
}

async function loadSitesAndRender() {
  await loadSites();
  await loadRules();
  render();
}

async function loadRulesAndRender() {
  await loadRules();
  render();
}

async function loadJobsAndRender() {
  await loadJobs();
  render();
}

async function loadTasksAndRender() {
  await loadTasks();
  render();
}

function startTaskPolling() {
  stopTaskPolling();
  state.pollEnabled = true;
  state.pollHandle = setInterval(async () => {
    if (state.route !== "tasks" || !state.token) return;
    await Promise.all([loadJobs(), loadTasks()]);
    render();
  }, 5000);
}

function stopTaskPolling() {
  state.pollEnabled = false;
  if (state.pollHandle) {
    clearInterval(state.pollHandle);
    state.pollHandle = null;
  }
}

async function mutateJobStatus(jobId, action, successLabel) {
  try {
    await apiFetch(`${API_BASE}/crawl/jobs/${jobId}/${action}`, { method: "PUT" });
    state.message = `作业 ${jobId} ${successLabel}。`;
    state.messageType = "success";
    await loadJobs();
    render();
  } catch (error) {
    state.message = error.message;
    state.messageType = "error";
    render();
  }
}

async function onCreateSite(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    await apiFetch(`${API_BASE}/sites`, {
      method: "POST",
      body: JSON.stringify({
        name: form.get("name"),
        code: form.get("code"),
        base_url: form.get("base_url"),
        domain: form.get("domain"),
        category: form.get("category") || null,
        crawl_mode: Number(form.get("crawl_mode") || 1),
        charset: null,
        remark: null,
      }),
    });
    state.message = "站点创建成功。";
    state.messageType = "success";
    event.currentTarget.reset();
    await Promise.all([loadSites(), loadRules(), loadJobs()]);
    render();
  } catch (error) {
    state.message = error.message;
    state.messageType = "error";
    render();
  }
}

async function onCreateRule(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const siteId = form.get("site_id");
  if (!siteId) return;
  try {
    await apiFetch(`${API_BASE}/sites/${siteId}/rules`, {
      method: "POST",
      body: JSON.stringify({
        rule_name: form.get("rule_name"),
        list_url: form.get("list_url") || null,
        list_selector: form.get("list_selector") || null,
        detail_selector: null,
        title_selector: form.get("title_selector") || null,
        content_selector: form.get("content_selector") || null,
        author_selector: form.get("author_selector") || null,
        publish_time_selector: form.get("publish_time_selector") || null,
        next_page_selector: form.get("next_page_selector") || null,
        extract_type: "css",
        is_pagination: form.get("is_pagination") === "true",
        max_depth: Number(form.get("max_depth") || 1),
      }),
    });
    state.message = "规则创建成功。";
    state.messageType = "success";
    event.currentTarget.reset();
    await Promise.all([loadRules(), loadJobs()]);
    render();
  } catch (error) {
    state.message = error.message;
    state.messageType = "error";
    render();
  }
}

async function onTestRule(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const ruleId = form.get("rule_id");
  if (!ruleId) return;
  try {
    const res = await apiFetch(`${API_BASE}/rules/${ruleId}/test`, {
      method: "POST",
      body: JSON.stringify({
        sample_url: form.get("sample_url") || null,
        sample_html: null,
      }),
    });
    state.message = `规则测试完成：发现 ${res.data.linkCount} 条链接，标题预览：${res.data.detailPreview?.title || "空"}`;
    state.messageType = "success";
    render();
  } catch (error) {
    state.message = error.message;
    state.messageType = "error";
    render();
  }
}

async function onCreateJob(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    await apiFetch(`${API_BASE}/crawl/jobs`, {
      method: "POST",
      body: JSON.stringify({
        job_name: form.get("job_name"),
        job_type: form.get("job_type"),
        site_id: Number(form.get("site_id")),
        rule_id: Number(form.get("rule_id")),
        cron_expr: form.get("cron_expr") || null,
        priority: Number(form.get("priority") || 5),
      }),
    });
    state.message = "作业创建成功。";
    state.messageType = "success";
    event.currentTarget.reset();
    await loadJobs();
    render();
  } catch (error) {
    state.message = error.message;
    state.messageType = "error";
    render();
  }
}

async function onSaveRequestConfig(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const siteId = form.get("site_id");
  try {
    await apiFetch(`${API_BASE}/sites/${siteId}/request-config`, {
      method: "PUT",
      body: JSON.stringify({
        headers_json: null,
        cookies_json: null,
        user_agent: form.get("user_agent") || null,
        proxy_enabled: form.get("proxy_enabled") === "true",
        timeout_ms: form.get("timeout_ms") ? Number(form.get("timeout_ms")) : null,
        retry_times: form.get("retry_times") ? Number(form.get("retry_times")) : null,
        sleep_min_ms: null,
        sleep_max_ms: null,
        rate_limit_per_minute: null,
      }),
    });
    state.message = `站点 ${siteId} 请求配置已保存。`;
    state.messageType = "success";
    const res = await apiFetch(`${API_BASE}/sites/${siteId}/request-config`);
    state.requestConfig = res.data;
    render();
  } catch (error) {
    state.message = error.message;
    state.messageType = "error";
    render();
  }
}

async function onSearchContents(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  state.contentFilters.keyword = String(form.get("keyword") || "").trim();
  state.contentFilters.siteId = String(form.get("site_id") || "").trim();
  state.contentsPage = 1;
  try {
    await loadContents();
    state.message =
      state.contentFilters.keyword || state.contentFilters.siteId
        ? "内容筛选已更新。"
        : "内容列表已刷新。";
    state.messageType = "success";
    render();
  } catch (error) {
    state.message = error.message;
    state.messageType = "error";
    render();
  }
}

async function bootApp() {
  try {
    await loadDashboard();
    await loadSites();
    await Promise.all([loadRules(), loadJobs(), loadTasks(), loadContents()]);
    render();
  } catch (error) {
    clearToken();
    state.error = "登录态失效，请重新登录。";
    render();
  }
}

function escapeHtml(input) {
  return input
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

if (state.token) {
  bootApp();
} else {
  render();
}
