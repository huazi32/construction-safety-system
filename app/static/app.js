const metricsEl = document.getElementById("metrics");
const recentListEl = document.getElementById("recent-list");
const alertListEl = document.getElementById("alert-list");
const rulesListEl = document.getElementById("rules-list");
const resultEmptyEl = document.getElementById("result-empty");
const resultPanelEl = document.getElementById("result-panel");
const detectorModeEl = document.getElementById("detector-mode");

function riskLabel(level) {
    const map = {
        low: "低风险",
        medium: "中风险",
        high: "高风险",
    };
    return map[level] || level;
}

function formatDate(value) {
    return value ? value.replace("T", " ") : "-";
}

function helmetMissingCount(summary) {
    return Math.max(summary.total_workers - summary.helmet_compliant, 0);
}

function helmetRate(summary) {
    if (!summary.total_workers) {
        return "0%";
    }
    return `${Math.round((summary.helmet_compliant / summary.total_workers) * 100)}%`;
}

function renderMetrics(stats) {
    const helmetMissing =
        typeof stats.helmet_missing_count === "number"
            ? stats.helmet_missing_count
            : Math.max(stats.worker_count - Math.round((stats.worker_count * stats.helmet_rate) / 100), 0);
    const items = [
        ["巡检次数", stats.inspection_count],
        ["识别人员数", stats.worker_count],
        ["安全帽合规率", `${stats.helmet_rate}%`],
        ["未戴安全帽人数", helmetMissing],
        ["高风险记录", stats.risk_breakdown.high || 0],
        ["平均评分", stats.average_score],
    ];

    metricsEl.innerHTML = items
        .map(
            ([label, value]) => `
        <article class="metric-box">
            <span class="label">${label}</span>
            <span class="value">${value}</span>
        </article>
    `,
        )
        .join("");
}

function renderRecent(items) {
    if (!items.length) {
        recentListEl.innerHTML = '<div class="empty-state">还没有巡检记录，先生成示例数据或上传现场图片。</div>';
        return;
    }

    recentListEl.innerHTML = items
        .map(
            (item) => `
        <article class="record-item">
            <h3>${item.site_name}</h3>
            <p class="meta">${formatDate(item.created_at)} · 评分 ${item.score} · ${riskLabel(item.risk_level)}</p>
            <div class="badge-row">
                <span class="badge">总人数 ${item.summary.total_workers}</span>
                <span class="badge">已戴安全帽 ${item.summary.helmet_compliant}</span>
                <span class="badge">未戴安全帽 ${helmetMissingCount(item.summary)}</span>
                <span class="badge">合规率 ${helmetRate(item.summary)}</span>
            </div>
        </article>
    `,
        )
        .join("");
}

function renderAlerts(items) {
    if (!items.length) {
        alertListEl.innerHTML = '<div class="empty-state">近期没有未戴安全帽告警。</div>';
        return;
    }

    alertListEl.innerHTML = items
        .map(
            (item) => `
        <article class="alert-item">
            <h3>${item.title}</h3>
            <p class="meta">${item.site_name} · ${formatDate(item.created_at)}</p>
            <div class="pill-row">
                <span class="pill ${item.severity}">${item.severity.toUpperCase()}</span>
            </div>
            <p>${item.detail}</p>
        </article>
    `,
        )
        .join("");
}

function renderRules(items) {
    const displayItems = items.length
        ? items
        : [
              {
                  title: "安全帽佩戴",
                  code: "helmet_required",
                  description: "进入施工区域的人员必须规范佩戴安全帽。",
              },
          ];
    rulesListEl.innerHTML = displayItems
        .map(
            (item) => `
        <article class="rule-item">
            <h3>${item.title}</h3>
            <p class="meta">规则编码：${item.code}</p>
            <p>${item.description}</p>
        </article>
    `,
        )
        .join("");
}

function renderResult(result) {
    resultEmptyEl.classList.add("hidden");
    resultPanelEl.classList.remove("hidden");

    const violations = result.violations.length
        ? result.violations
              .map(
                  (item) => `
            <div class="violation-card">
                <strong>${item.title}</strong>
                <p class="meta">${item.severity.toUpperCase()} · 涉及人数 ${item.count}</p>
                <p>${item.detail}</p>
            </div>
        `,
              )
              .join("")
        : '<div class="violation-card">当前巡检未发现明显未佩戴安全帽风险。</div>';

    const recommendations = result.recommendations
        .map((item) => `<div class="recommendation-card">${item}</div>`)
        .join("");

    const snapshot = result.image_url
        ? `<img class="snapshot" src="${result.image_url}" alt="现场快照" />`
        : '<div class="empty-state">当前未保存上传图片，但识别和风险评估已经完成。</div>';

    resultPanelEl.innerHTML = `
        <div class="result-layout">
            ${snapshot}
            <div class="pill-row">
                <span class="pill ${result.risk_level}">${riskLabel(result.risk_level)}</span>
                <span class="badge">评分 ${result.score}</span>
                <span class="badge">模式 ${result.summary.detector_mode}</span>
            </div>
            <div class="badge-row">
                <span class="badge">总人数 ${result.summary.total_workers}</span>
                <span class="badge">已戴安全帽 ${result.summary.helmet_compliant}</span>
                <span class="badge">未戴安全帽 ${helmetMissingCount(result.summary)}</span>
                <span class="badge">合规率 ${helmetRate(result.summary)}</span>
            </div>
            <div>
                <h3>未戴安全帽风险</h3>
                <div class="violation-list">${violations}</div>
            </div>
            <div>
                <h3>整改建议</h3>
                <div class="recommendation-list">${recommendations}</div>
            </div>
        </div>
    `;
}

async function loadHealth() {
    const response = await fetch("/health");
    const data = await response.json();
    detectorModeEl.textContent = `检测模式：${data.detector_mode}`;
}

async function loadRules() {
    const response = await fetch("/api/rules");
    const data = await response.json();
    renderRules(data.items || []);
}

async function loadDashboard() {
    const response = await fetch("/api/dashboard");
    const data = await response.json();
    renderMetrics(data.stats);
    renderRecent(data.recent || []);
    renderAlerts(data.recent_alerts || []);
}

async function postSeed() {
    const response = await fetch("/api/seed-demo", { method: "POST" });
    if (!response.ok) {
        throw new Error("生成示例数据失败");
    }
    await loadDashboard();
}

async function submitAnalyze(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const formData = new FormData(form);
    const response = await fetch("/api/analyze", {
        method: "POST",
        body: formData,
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "分析失败");
    }

    const result = await response.json();
    renderResult(result);
    await loadDashboard();
}

document.getElementById("seed-btn").addEventListener("click", async () => {
    try {
        await postSeed();
    } catch (error) {
        alert(error.message);
    }
});

document.getElementById("analyze-form").addEventListener("submit", async (event) => {
    try {
        await submitAnalyze(event);
    } catch (error) {
        alert(error.message);
    }
});

Promise.all([loadHealth(), loadRules(), loadDashboard()]).catch((error) => {
    console.error(error);
});
