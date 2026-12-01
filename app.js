/* NOVATECH 360 — Static Cross-Functional BI Dashboard (GitHub Pages & Vercel) */
(() => {
  "use strict";

  const WORKSPACES = [
    { id: "executive", label: "Executive", title: "Executive Overview", desc: "Enterprise-wide performance pulse across Revenue, Procurement, Manufacturing, Workforce, Working Capital, and Quality." },
    { id: "organisation", label: "Organisation", title: "Organisation & Workforce Analytics", desc: "Workforce roster, 6M-record attendance tracking, shift distribution, overtime intensity, and plant capacity." },
    { id: "product", label: "Product", title: "Product Portfolio & Engineering BOM Analytics", desc: "SKU Make/Buy mix, product revisions, 15-position BOM structures, scrap allowances, and MRP lead times." },
    { id: "procurement", label: "Procurement", title: "Procurement & Supplier Intelligence", desc: "Purchasing efficiency, supplier dependency, goods receipt quality, purchase returns, PPV, and supplier risk." },
    { id: "inventory", label: "Inventory", title: "Inventory & Warehouse Control", desc: "Closing stock valuation (2026-12-31), 1.2M movement ledger inflows/outflows, quarantine exposure, DIO, and cycle counts." },
    { id: "manufacturing", label: "Manufacturing", title: "Manufacturing Operations & Production Efficiency", desc: "Production output, yield, routing run-time variances, planned vs. unplanned downtime, and plant-level outliers." },
    { id: "quality", label: "Quality", title: "Quality Assurance, Compliance & Warranty", desc: "Final inspections, characteristic tolerances, nonconformances, CAPA closure velocity, customer complaints, and audits." },
    { id: "sales", label: "Sales", title: "Sales, Fulfilment & Commercial Performance", desc: "Order intake, shipment execution, billing coverage gap, customer segments, dealer targets, and returns." },
    { id: "finance", label: "Finance", title: "Finance, Treasury & General Ledger", desc: "GL recognized revenue & expenses, approved budget baselines, AR/AP subledgers, settlement velocity, and banking." },
    { id: "cross_functional", label: "Cross-Functional", title: "Cross-Functional Enterprise Intelligence", desc: "End-to-end diagnostic workflows A–F linking Procurement, Inventory, Manufacturing, Quality, Sales, Finance, and Workforce." }
  ];

  const WORKFLOW_TABS = [
    { id: "wf-a", label: "A. Procure-to-Pay" },
    { id: "wf-b", label: "B. Plan-to-Produce" },
    { id: "wf-c", label: "C. Order-to-Cash" },
    { id: "wf-d", label: "D. Quality-to-Profitability" },
    { id: "wf-e", label: "E. Inventory-to-Working-Capital" },
    { id: "wf-f", label: "F. Workforce-to-Production" }
  ];

  const state = {
    meta: null,
    snapshots: new Map(),
    presetId: "full",
    workspaceId: "executive",
    workflowTabId: "wf-a",
    entityId: "",
    plantId: "",
    categoryId: "",
    tableState: new Map(),
    qaHistory: new Map()
  };

  const colorMedia = window.matchMedia("(prefers-color-scheme: dark)");

  function getSystemScheme() {
    return colorMedia.matches ? "dark" : "light";
  }

  function getEffectiveScheme() {
    const meta = document.querySelector('meta[name="color-scheme"]');
    const content = meta ? meta.content : "light dark";
    if (content === "dark" || content === "light") return content;
    return getSystemScheme();
  }

  function getThemeTokens() {
    const isDark = getEffectiveScheme() === "dark";
    if (isDark) {
      return {
        isDark: true,
        bgCard: "#111C33",
        textPrimary: "#E2E8F0",
        textSecondary: "#94A3B8",
        grid: "#1E2D4A",
        gold: "#E5B84B",
        green: "#22C55E",
        amber: "#F59E0B",
        red: "#EF4444",
        palette: ["#60A5FA", "#3B82F6", "#93C5FD", "#1D4ED8", "#E5B84B", "#94A3B8"]
      };
    }
    return {
      isDark: false,
      bgCard: "#FFFFFF",
      textPrimary: "#172B4D",
      textSecondary: "#65758B",
      grid: "#E5E9F0",
      gold: "#D5A63C",
      green: "#15803D",
      amber: "#B45309",
      red: "#B91C1C",
      palette: ["#172B4D", "#2878C8", "#5B9BD5", "#8BB8E8", "#D5A63C", "#65758B"]
    };
  }

  function toggleColorScheme() {
    const currentRendered = getEffectiveScheme();
    const target = currentRendered === "dark" ? "light" : "dark";
    const sys = getSystemScheme();
    const meta = document.querySelector('meta[name="color-scheme"]');

    try {
      if (target === sys) {
        localStorage.removeItem("color-scheme");
        if (meta) meta.content = "light dark";
      } else {
        localStorage.setItem("color-scheme", target);
        if (meta) meta.content = target;
      }
    } catch {
      if (meta) meta.content = target;
    }
    renderActiveWorkspace();
  }

  function escapeHtml(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function fmtCurrency(val, decimals = 0) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "$0";
    const n = Number(val);
    const sign = n < 0 ? "-" : "";
    return `${sign}$${Math.abs(n).toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;
  }

  function fmtInt(val) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "0";
    return Math.round(Number(val)).toLocaleString("en-US");
  }

  function fmtPct(val, decimals = 2) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "0.00%";
    return `${Number(val).toFixed(decimals)}%`;
  }

  function fmtNum(val, decimals = 2) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "0";
    const n = Number(val);
    return Math.abs(n % 1) > 1e-6
      ? n.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
      : Math.round(n).toLocaleString("en-US");
  }

  function getSelectedFiltersMeta() {
    const meta = state.meta;
    const entity = state.entityId ? meta.entities.find((e) => String(e.legal_entity_id) === state.entityId) : null;
    const plant = state.plantId ? meta.plants.find((p) => String(p.plant_id) === state.plantId) : null;
    const cat = state.categoryId ? meta.categories.find((c) => String(c.category_id) === state.categoryId) : null;
    return { entity, plant, cat };
  }

  function filterRows(rows) {
    if (!Array.isArray(rows)) return [];
    const { entity, plant, cat } = getSelectedFiltersMeta();
    return rows.filter((r) => {
      if (entity) {
        if ("legal_entity_id" in r && String(r.legal_entity_id) !== String(entity.legal_entity_id)) return false;
        if ("entity_code" in r && r.entity_code !== entity.entity_code) return false;
        if ("entity_name" in r && r.entity_name !== entity.entity_name) return false;
      }
      if (plant) {
        if ("plant_id" in r && String(r.plant_id) !== String(plant.plant_id)) return false;
        if ("plant_code" in r && r.plant_code !== plant.plant_code) return false;
        if ("plant_name" in r && r.plant_name !== plant.plant_name) return false;
      }
      if (cat) {
        if ("category_id" in r && String(r.category_id) !== String(cat.category_id)) return false;
        if ("category_code" in r && r.category_code !== cat.category_code) return false;
        if ("category_name" in r && r.category_name !== cat.category_name) return false;
      }
      return true;
    });
  }

  function buildScopeLabel(snap) {
    const { entity, plant, cat } = getSelectedFiltersMeta();
    const parts = [
      `Window: ${snap.label}`,
      `Entities: ${entity ? entity.entity_code : "All (12)"}`,
      `Plants: ${plant ? plant.plant_code : "All (40)"}`,
      `Categories: ${cat ? cat.category_name : "All (80)"}`
    ];
    return parts.join(" | ");
  }

  function renderKpis(kpis, highlightKeys = []) {
    const hi = new Set(highlightKeys);
    return `<div class="kpi-grid">${(kpis || []).map((k) => {
      const goldCls = hi.has(k.key) ? " gold" : "";
      let deltaHtml;
      if (k.delta_pct !== null && k.delta_pct !== undefined) {
        const arrow = k.delta_pct > 0 ? "&#9650;" : (k.delta_pct < 0 ? "&#9660;" : "&bull;");
        deltaHtml = `<div class="kpi-delta ${escapeHtml(k.status)}">${arrow} ${k.delta_pct >= 0 ? "+" : ""}${Number(k.delta_pct).toFixed(2)}% vs prior</div>`;
      } else {
        const lblMap = { good: "On Target", warn: "Watch", bad: "Alert", neutral: "Baseline" };
        deltaHtml = `<div class="kpi-delta ${escapeHtml(k.status)}">${lblMap[k.status] || "Baseline"}</div>`;
      }
      const src = (k.source_tables || []).slice(0, 2).join(", ");
      const subHtml = src ? `<div class="kpi-sub" title="${escapeHtml(src)}">Source: ${escapeHtml(src)}</div>` : "";
      return `
        <div class="kpi-card${goldCls}">
          <div class="kpi-label">${escapeHtml(k.label)}</div>
          <div class="kpi-value">${escapeHtml(k.formatted)}</div>
          ${deltaHtml}
          ${subHtml}
        </div>
      `;
    }).join("")}</div>`;
  }

  function renderMiniMetrics(items) {
    return `<div class="metrics-strip">${items.map((m) => `
      <div class="metric-mini">
        <div class="label">${escapeHtml(m.label)}</div>
        <div class="val">${escapeHtml(m.value)}</div>
        ${m.sub ? `<div class="sub">${escapeHtml(m.sub)}</div>` : ""}
      </div>
    `).join("")}</div>`;
  }

  function renderTableCard(id, title, rows, opts = {}) {
    const currencyCols = new Set(opts.currencyCols || []);
    const pctCols = new Set(opts.pctCols || []);
    const intCols = new Set(opts.intCols || []);
    const pageSize = opts.pageSize || 15;
    const searchable = opts.searchable !== false;
    const totalCountOverride = opts.totalCountOverride;
    const safeRows = Array.isArray(rows) ? rows : [];

    if (!state.tableState.has(id)) {
      state.tableState.set(id, { page: 1, query: "" });
    }
    const ts = state.tableState.get(id);
    const q = ts.query.trim().toLowerCase();
    const filtered = q
      ? safeRows.filter((r) => Object.values(r).some((v) => String(v ?? "").toLowerCase().includes(q)))
      : safeRows;

    const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
    if (ts.page > totalPages) ts.page = totalPages;
    const start = (ts.page - 1) * pageSize;
    const pageRows = filtered.slice(start, start + pageSize);
    const cols = safeRows.length ? Object.keys(safeRows[0]) : [];
    const capId = `cap-${id}`;

    let bodyHtml = "";
    if (!filtered.length) {
      bodyHtml = `<div class="empty-state">No records match the current filter or search query.</div>`;
    } else {
      const numericCols = new Set();
      cols.forEach((c) => {
        const hasNum = pageRows.some((r) => typeof r[c] === "number") || currencyCols.has(c) || pctCols.has(c) || intCols.has(c);
        if (hasNum) numericCols.add(c);
      });

      const thead = cols.map((c) => {
        const cls = numericCols.has(c) ? ' class="num-col"' : "";
        return `<th scope="col"${cls}>${escapeHtml(c.replace(/_/g, " ").replace(/\b\w/g, (m) => m.toUpperCase()))}</th>`;
      }).join("");

      const tbody = pageRows.map((r) => {
        const cells = cols.map((c, idx) => {
          const val = r[c];
          const label = c.replace(/_/g, " ").replace(/\b\w/g, (m) => m.toUpperCase());
          let txt = "—";
          if (val !== null && val !== undefined && val !== "") {
            if (currencyCols.has(c)) txt = fmtCurrency(val, 2);
            else if (pctCols.has(c)) txt = fmtPct(val, 2);
            else if (intCols.has(c)) txt = fmtInt(val);
            else if (typeof val === "number") txt = fmtNum(val, 2);
            else txt = String(val);
          }
          const cls = numericCols.has(c) ? ' class="num-col"' : "";
          if (idx === 0) {
            return `<th scope="row">${escapeHtml(txt)}</th>`;
          }
          return `<td${cls} data-label="${escapeHtml(label)}">${escapeHtml(txt)}</td>`;
        }).join("");
        return `<tr>${cells}</tr>`;
      }).join("");

      bodyHtml = `
        <div tabindex="0" role="region" aria-labelledby="${escapeHtml(capId)}" class="table-wrapper">
          <table class="fin-table">
            <caption id="${escapeHtml(capId)}">${escapeHtml(title || "Data table")}</caption>
            <thead><tr>${thead}</tr></thead>
            <tbody>${tbody}</tbody>
          </table>
        </div>
      `;
    }

    const totalInfo = totalCountOverride && !q
      ? `${filtered.length.toLocaleString("en-US")} previewed of ${Number(totalCountOverride).toLocaleString("en-US")} DB rows`
      : `${filtered.length.toLocaleString("en-US")} rows`;

    const toolbar = (searchable || filtered.length > pageSize) ? `
      <div class="table-toolbar">
        ${searchable ? `<input type="search" data-table-search="${escapeHtml(id)}" value="${escapeHtml(ts.query)}" placeholder="Filter rows..." aria-label="Filter ${escapeHtml(title || id)}">` : "<span></span>"}
        <div class="pagination-bar">
          <button type="button" data-table-prev="${escapeHtml(id)}" ${ts.page <= 1 ? "disabled" : ""}>&#9664; Prev</button>
          <span>Page <strong>${ts.page}</strong> of <strong>${totalPages}</strong> (${totalInfo})</span>
          <button type="button" data-table-next="${escapeHtml(id)}" ${ts.page >= totalPages ? "disabled" : ""}>Next &#9654;</button>
        </div>
      </div>
    ` : "";

    return `
      <div class="panel-card" data-table-card="${escapeHtml(id)}">
        ${title ? `<div class="section-title" id="${escapeHtml(capId)}">${escapeHtml(title)}</div>` : `<span id="${escapeHtml(capId)}" hidden>${escapeHtml(id)}</span>`}
        ${toolbar}
        ${bodyHtml}
      </div>
    `;
  }

  function renderAnomaliesCard(id, title, anomalies) {
    if (!anomalies || !anomalies.length) {
      return `
        <div class="panel-card">
          <div class="section-title">${escapeHtml(title)}</div>
          <div class="empty-state">No statistical anomalies (|z| &ge; 2.0 or IQR outlier) detected under current filters.</div>
        </div>
      `;
    }
    return renderTableCard(id, title, anomalies, { pageSize: 10, searchable: false });
  }

  function answerOfflineQuestion(question, wsData, wsTitle) {
    const q = question.toLowerCase();
    const ctx = wsData.context || {};
    const kpis = ctx.enterprise_kpis || ctx.kpis || [];
    const anomalies = ctx.detected_anomalies || wsData.anomalies || [];
    const patterns = ctx.cross_domain_patterns || wsData.patterns || [];
    const corrs = ctx.statistical_correlations || wsData.correlations || [];

    const bullets = [];
    const kpiMatches = kpis.filter((k) => {
      const words = k.label.toLowerCase().split(/\s+/).filter((w) => w.length > 3);
      return words.some((w) => q.includes(w));
    });
    const showKpis = (kpiMatches.length ? kpiMatches : kpis).slice(0, 5);
    showKpis.forEach((k) => {
      const d = k.delta_pct !== null && k.delta_pct !== undefined ? ` (${k.delta_pct >= 0 ? "+" : ""}${k.delta_pct.toFixed(2)}% vs prior)` : "";
      bullets.push(`• <strong>${escapeHtml(k.label)}</strong>: ${escapeHtml(k.formatted)}${escapeHtml(d)}`);
    });

    if (anomalies.length && (q.includes("anomal") || q.includes("risk") || q.includes("plant") || q.includes("outlier") || q.includes("why") || q.includes("issue"))) {
      anomalies.slice(0, 4).forEach((a) => {
        bullets.push(`• <strong>Anomaly (${escapeHtml(a.entity)})</strong>: ${escapeHtml(a.metric)} = ${escapeHtml(a.value)} vs mean ${escapeHtml(a.baseline_mean)} (z = ${escapeHtml(a.z_score)}, ${escapeHtml(a.severity)})`);
      });
    }

    if (patterns.length && (q.includes("cross") || q.includes("pattern") || q.includes("unbilled") || q.includes("copq") || q.includes("risk") || q.includes("impact"))) {
      patterns.slice(0, 3).forEach((p) => {
        bullets.push(`• <strong>${escapeHtml(p.title)}</strong> [${escapeHtml(p.severity)}]: ${escapeHtml(p.observed_fact)}`);
      });
    }

    if (corrs.length && (q.includes("corr") || q.includes("overtime") || q.includes("workforce") || q.includes("driver"))) {
      corrs.slice(0, 3).forEach((c) => {
        bullets.push(`• <strong>${escapeHtml(c.relationship || c.metric_pair || "Correlation")}</strong>: Pearson r = ${escapeHtml(c.pearson_r)}, Spearman rho = ${escapeHtml(c.spearman_rho)}`);
      });
    }

    const insight = wsData.insight || {};
    if (insight.recommended_actions) {
      bullets.push(`• <strong>Recommended Focus</strong>: ${escapeHtml(insight.recommended_actions)}`);
    }

    return `
      <div><strong>${escapeHtml(wsTitle)} — Grounded Stage-A Response</strong></div>
      <div style="margin-top:0.35rem;line-height:1.5;">${bullets.join("<br>")}</div>
    `;
  }

  function renderAiPanel(wsKey, wsData, wsTitle) {
    const insight = wsData.insight || {};
    const meta = insight._meta || {};
    const ctx = wsData.context || {};
    const analystRole = ctx.analyst_role || `${wsTitle} Analyst`;
    const layer = ctx.layer || "Layer 1 - Domain Analyst";

    const sections = [
      ["1. Performance Summary", "performance_summary", ""],
      ["2. Positive Developments", "positive_developments", "green"],
      ["3. Areas of Concern", "areas_of_concern", "amber"],
      ["4. Anomaly Detection", "anomaly_detection", "red"],
      ["5. Possible Explanations (Hypotheses)", "possible_explanations", ""],
      ["6. Business Impact", "business_impact", "gold"],
      ["7. Recommended Actions", "recommended_actions", "green"],
      ["8. Supporting Evidence & Lineage", "supporting_evidence", "gold"]
    ];

    const boxes = sections.map(([title, key, cls]) => `
      <div class="ai-box">
        <div class="ai-box-title ${cls}">${escapeHtml(title)}</div>
        <div class="ai-box-body">${escapeHtml(insight[key] || "No findings recorded.")}</div>
      </div>
    `).join("");

    const history = state.qaHistory.get(wsKey) || [];
    const qaHtml = history.map((item) => `
      <div class="qa-answer">
        <div><strong>Q:</strong> ${escapeHtml(item.q)}</div>
        <div style="margin-top:0.35rem;">${item.aHtml}</div>
      </div>
    `).join("");

    return `
      <section class="ai-panel" aria-label="AI Intelligence Panel">
        <div class="ai-panel-head">
          <h3>${escapeHtml(analystRole)} <span class="pill pill-blue">${escapeHtml(layer)}</span></h3>
        </div>
        <div class="ai-meta">
          <strong>Engine:</strong> ${escapeHtml(meta.mode || "Stage-A Deterministic")} &bull;
          <strong>Window:</strong> ${escapeHtml(ctx.reporting_window || "")} &bull;
          <strong>Generated:</strong> ${escapeHtml(String(meta.timestamp_utc || "").slice(0, 19))}Z
        </div>
        <div class="ai-grid">${boxes}</div>
        <div class="qa-box">
          <form class="qa-form" data-qa-form="${escapeHtml(wsKey)}">
            <input type="text" name="question" placeholder="Ask ${escapeHtml(analystRole)} about KPIs, plant outliers, or patterns..." aria-label="Ask ${escapeHtml(analystRole)}">
            <button type="submit">Ask Analyst</button>
          </form>
          <div data-qa-list="${escapeHtml(wsKey)}">${qaHtml}</div>
        </div>
      </section>
    `;
  }

  function plotLayout(title, height = 350, extra = {}) {
    const t = getThemeTokens();
    return Object.assign({
      title: { text: title, font: { size: 13.5, color: t.textPrimary }, x: 0.01, xanchor: "left", y: 0.96, yanchor: "top" },
      height,
      paper_bgcolor: t.bgCard,
      plot_bgcolor: t.bgCard,
      font: { color: t.textPrimary, family: "Inter, Segoe UI, sans-serif", size: 12 },
      margin: { l: 55, r: 45, t: 68, b: 44 },
      legend: { orientation: "h", yanchor: "bottom", y: 1.01, xanchor: "left", x: 0, font: { size: 11 } },
      xaxis: Object.assign({ gridcolor: t.grid, linecolor: t.grid, zeroline: false }, extra.xaxis || {}),
      yaxis: Object.assign({ gridcolor: t.grid, linecolor: t.grid, zeroline: false }, extra.yaxis || {})
    }, extra);
  }

  function drawChart(elId, traces, layout) {
    const el = document.getElementById(elId);
    if (!el || typeof window.Plotly === "undefined") return;
    window.Plotly.react(el, traces, layout, { responsive: true, displayModeBar: false });
  }

  function renderWorkspaceHtml(wsId, snap) {
    const t = getThemeTokens();
    const wsMeta = WORKSPACES.find((w) => w.id === wsId) || WORKSPACES[0];
    const header = `
      <div class="workspace-header">
        <h2>${escapeHtml(wsMeta.title)}</h2>
        <p>${escapeHtml(wsMeta.desc)}</p>
      </div>
    `;

    if (wsId === "executive") {
      const d = snap.executive;
      const ex = d.extra || {};
      const cf = snap.cross_functional;
      const alertsHtml = (d.patterns && d.patterns.length)
        ? d.patterns.slice(0, 4).map((p) => {
            const cls = { High: "pill-red", Medium: "pill-amber", Info: "pill-blue" }[p.severity] || "pill-blue";
            return `
              <div class="alert-card">
                <div><span class="pill ${cls}">${escapeHtml(p.severity)}</span> <strong>${escapeHtml(p.title)}</strong></div>
                <p>${escapeHtml(p.observed_fact)}</p>
                <div class="meta">Domains: ${escapeHtml((p.domains || []).join(", "))}</div>
              </div>
            `;
          }).join("")
        : `<div class="empty-state">No cross-functional divergence alerts triggered.</div>`;

      return header +
        renderKpis(d.kpis, ["invoiced_rev", "yield_pct", "inv_value"]) +
        renderMiniMetrics([
          { label: "Unbilled Shipments", value: fmtPct(ex.unbilled_ship_pct, 2), sub: "Shipped units not yet invoiced" },
          { label: "Scrap & Rework Cost", value: fmtCurrency(ex.scrap_rework_cost, 0) },
          { label: "Cash Conversion Cycle", value: `${Number(cf.i2wc.ccc_days || 0).toFixed(1)} days` },
          { label: "Cost of Poor Quality (COPQ)", value: fmtCurrency(cf.q2p.total_copq, 0), sub: `${Number(cf.q2p.copq_pct_revenue || 0).toFixed(2)}% of rev` }
        ]) +
        `<div class="two-col wide-left">
          <div class="panel-card"><div id="chart-exec-trend" class="chart-box"></div></div>
          <div class="panel-card"><div class="section-title">Priority Cross-Functional Alerts</div><div class="alert-stack">${alertsHtml}</div></div>
        </div>` +
        renderTableCard("exec-entities", "Legal Entity Performance Scoreboard", filterRows(d.entity_summary), {
          currencyCols: ["revenue", "quality_loss"],
          pctCols: ["yield_pct"],
          intCols: ["good_qty", "rej_qty"],
          pageSize: 12
        }) +
        renderAnomaliesCard("exec-anomalies", "Entity-Level Anomaly Monitor", d.anomalies) +
        renderAiPanel("executive", d, wsMeta.title);
    }

    if (wsId === "organisation") {
      const d = snap.organisation;
      return header +
        renderKpis(d.kpis, ["att_rate", "ot_hours"]) +
        `<div class="two-col wide-left">
          <div class="panel-card"><div id="chart-org-trend" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-org-dept" class="chart-box"></div></div>
        </div>
        <div class="two-col">
          ${renderTableCard("org-shift", "Shift Allocation & Attendance Breakdown", d.by_shift, { pctCols: ["attendance_rate"], intCols: ["scheduled_shifts", "present_shifts"], searchable: false })}
          <div class="panel-card"><div id="chart-org-shift" class="chart-box"></div></div>
        </div>` +
        renderTableCard("org-plant", "Top Plants by Overtime Load & Attendance Rate", filterRows(d.by_plant), {
          pctCols: ["attendance_rate"],
          intCols: ["scheduled_shifts", "absent_shifts"],
          pageSize: 15
        }) +
        renderAnomaliesCard("org-anomalies", "Plant Workforce Exception Monitor", d.anomalies) +
        renderTableCard("org-roster", "Employee Directory", filterRows(d.roster_page), {
          pageSize: 15,
          totalCountOverride: d.roster_total
        }) +
        renderAiPanel("organisation", d, wsMeta.title);
    }

    if (wsId === "product") {
      const d = snap.product;
      const b = d.bom_stats || {};
      return header +
        renderKpis(d.kpis, ["total_skus", "released_boms"]) +
        `<div class="two-col">
          <div class="panel-card"><div id="chart-prod-cat" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-prod-top" class="chart-box"></div></div>
        </div>` +
        renderMiniMetrics([
          { label: "Released Product Revisions", value: fmtInt(b.released_revisions) },
          { label: "Mandatory BOM Component Lines", value: fmtInt(b.required_lines) },
          { label: "Optional BOM Component Lines", value: fmtInt(b.optional_lines) }
        ]) +
        renderTableCard("prod-top", "Top Products Revenue & Volume Breakdown", filterRows(d.top_revenue_products), {
          currencyCols: ["revenue_usd"],
          intCols: ["units_billed"]
        }) +
        renderAnomaliesCard("prod-anomalies", "Top SKU Revenue Outlier Detection", d.anomalies) +
        renderTableCard("prod-sku", "Product Catalog Explorer", filterRows(d.sku_page), {
          currencyCols: ["avg_unit_cost"],
          pageSize: 15,
          totalCountOverride: d.sku_total
        }) +
        renderAiPanel("product", d, wsMeta.title);
    }

    if (wsId === "procurement") {
      const d = snap.procurement;
      const ppv = d.ppv || {};
      const ps = d.perf_scores || {};
      return header +
        renderKpis(d.kpis, ["po_spend", "gr_reject"]) +
        renderMiniMetrics([
          { label: "Catalogue Quote PPV", value: fmtCurrency(ppv.quote_ppv, 2), sub: `${fmtInt(ppv.exceptions)} line variances` },
          { label: "Supplier Quality Score", value: `${Number(ps.avg_quality || 0).toFixed(2)}/100` },
          { label: "Supplier Delivery Score", value: `${Number(ps.avg_delivery || 0).toFixed(2)}/100` },
          { label: "Supplier Cost Score", value: `${Number(ps.avg_cost || 0).toFixed(2)}/100` }
        ]) +
        `<div class="two-col wide-left">
          <div class="panel-card"><div id="chart-proc-trend" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-proc-risk" class="chart-box"></div></div>
        </div>
        <div class="two-col">
          ${renderTableCard("proc-ret-tbl", "Purchase Returns by Reason", d.returns_by_reason, { currencyCols: ["return_value"], intCols: ["returns", "return_qty"], searchable: false })}
          <div class="panel-card"><div id="chart-proc-ret" class="chart-box"></div></div>
        </div>` +
        renderTableCard("proc-sup", "Top Suppliers by Spend & GR Quality", d.top_suppliers, {
          currencyCols: ["spend_usd"],
          pctCols: ["reject_pct"],
          intCols: ["po_count", "received_qty", "rejected_qty"]
        }) +
        renderAnomaliesCard("proc-anomalies", "Supplier GR Rejection Rate Outliers", d.anomalies) +
        renderTableCard("proc-pos", "Purchase Orders Register", filterRows(d.po_page), {
          currencyCols: ["net_amount"],
          pageSize: 15,
          totalCountOverride: d.po_total
        }) +
        renderAiPanel("procurement", d, wsMeta.title);
    }

    if (wsId === "inventory") {
      const d = snap.inventory;
      return header +
        renderKpis(d.kpis, ["inv_val", "dio", "quarantine"]) +
        `<div class="two-col wide-left">
          <div class="panel-card"><div id="chart-inv-trend" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-inv-wh" class="chart-box"></div></div>
        </div>
        <div class="two-col">
          ${renderTableCard("inv-txn", "Movement Volume & Value by Transaction Type", d.by_txn_type, { currencyCols: ["total_value"], intCols: ["txn_count", "total_units"], searchable: false })}
          ${renderTableCard("inv-plant", "Top Plants by Closing Inventory Value", filterRows(d.by_plant), { currencyCols: ["est_value_usd"], intCols: ["on_hand_units", "quarantine_units"] })}
        </div>` +
        renderAnomaliesCard("inv-anomalies", "Plant Quarantine Stock Outliers", d.anomalies) +
        renderTableCard("inv-bal", "Closing Inventory Balances by SKU & Warehouse", filterRows(d.balance_page), {
          currencyCols: ["est_value_usd"],
          intCols: ["on_hand_qty"],
          pageSize: 15,
          totalCountOverride: d.balance_total
        }) +
        renderAiPanel("inventory", d, wsMeta.title);
    }

    if (wsId === "manufacturing") {
      const d = snap.manufacturing;
      return header +
        renderKpis(d.kpis, ["yield_pct", "run_var", "sr_cost"]) +
        `<div class="two-col wide-left">
          <div class="panel-card"><div id="chart-mfg-trend" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-mfg-dt" class="chart-box"></div></div>
        </div>
        <div class="two-col">
          <div class="panel-card"><div id="chart-mfg-rej" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-mfg-sr" class="chart-box"></div></div>
        </div>` +
        renderTableCard("mfg-plant", "Plant Manufacturing Performance (Sorted by Rejection Rate)", filterRows(d.by_plant), {
          currencyCols: ["scrap_rework_cost"],
          pctCols: ["reject_rate_pct", "run_var_pct"],
          intCols: ["orders", "good_qty", "rejected_qty"],
          pageSize: 16
        }) +
        renderAnomaliesCard("mfg-anomalies", "Plant Manufacturing Outliers (Rejection & Run-Time Variance)", d.anomalies) +
        renderTableCard("mfg-orders", "Production Orders Register (Highest Rejections First)", filterRows(d.order_page), {
          intCols: ["released_quantity", "good_qty", "rejected_qty"],
          pageSize: 15,
          totalCountOverride: d.order_total
        }) +
        renderAiPanel("manufacturing", d, wsMeta.title);
    }

    if (wsId === "quality") {
      const d = snap.quality;
      return header +
        renderKpis(d.kpis, ["pass_rate", "spec_pct", "warranty_cost"]) +
        `<div class="two-col wide-left">
          <div class="panel-card"><div id="chart-qual-trend" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-qual-disp" class="chart-box"></div></div>
        </div>
        <div class="two-col">
          ${renderTableCard("qual-comp-tbl", "Customer Complaints & Warranty Cost by Category", d.complaints_by_category, { currencyCols: ["resolution_cost"], intCols: ["complaints"], searchable: false })}
          <div class="panel-card"><div id="chart-qual-comp" class="chart-box"></div></div>
        </div>` +
        renderTableCard("qual-plant", "Plant Quality Inspection Scorecard", filterRows(d.by_plant), {
          pctCols: ["pass_rate_pct", "defect_rate_pct"],
          intCols: ["inspections", "failed_lots"]
        }) +
        renderAnomaliesCard("qual-anomalies", "Plant Sample Defect Rate Outliers", d.anomalies) +
        renderTableCard("qual-nc", "Nonconformance Register", filterRows(d.nc_page), {
          intCols: ["quantity_affected"],
          pageSize: 15,
          totalCountOverride: d.nc_total
        }) +
        renderAiPanel("quality", d, wsMeta.title);
    }

    if (wsId === "sales") {
      const d = snap.sales;
      const ex = d.extra || {};
      return header +
        renderKpis(d.kpis, ["invoiced_val", "bill_cov", "unbilled_val"]) +
        renderMiniMetrics([
          { label: "Unbilled Shipped Volume", value: `${fmtInt(ex.unbilled_units)} units`, sub: "Shipped quantity minus invoiced quantity" },
          { label: "Avg Delivery Timing vs Expected", value: `${Number(ex.avg_delivery_delta_days || 0) >= 0 ? "+" : ""}${Number(ex.avg_delivery_delta_days || 0).toFixed(2)} days` }
        ]) +
        `<div class="two-col wide-left">
          <div class="panel-card"><div id="chart-sales-trend" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-sales-seg" class="chart-box"></div></div>
        </div>
        <div class="two-col">
          ${renderTableCard("sales-seg-tbl", "Segment Fulfilment & Billing Coverage", d.by_segment, { currencyCols: ["order_value", "shipped_value", "invoiced_revenue"], pctCols: ["billed_pct"], intCols: ["orders"], searchable: false })}
          ${renderTableCard("sales-ret-tbl", "Sales Returns by Reason", d.returns_by_reason, { currencyCols: ["credit_value"], intCols: ["returns", "returned_qty"], searchable: false })}
        </div>` +
        (d.dealer_targets && d.dealer_targets.length
          ? renderTableCard("sales-dealer", "Dealer Revenue Targets by Tier", d.dealer_targets, { currencyCols: ["target_revenue"], intCols: ["dealers"], searchable: false })
          : "") +
        renderAnomaliesCard("sales-anomalies", "Period Revenue Anomaly Detection", d.anomalies) +
        renderTableCard("sales-cust", "Customer Revenue & Open AR Directory", d.customer_page, {
          currencyCols: ["invoiced_revenue_usd", "open_ar_usd"],
          intCols: ["invoices"],
          pageSize: 15,
          totalCountOverride: d.customer_total
        }) +
        renderAiPanel("sales", d, wsMeta.title);
    }

    if (wsId === "finance") {
      const d = snap.finance;
      const ex = d.extra || {};
      return header +
        renderKpis(d.kpis, ["gl_rev", "ar_open", "ar_coll_pct"]) +
        renderMiniMetrics([
          { label: "AR Settlement Lag", value: `${Number(ex.ar_lag_days || 0).toFixed(2)} days`, sub: "vs 30.0d terms" },
          { label: "AP Settlement Lag", value: `${Number(ex.ap_lag_days || 0).toFixed(2)} days`, sub: "vs 30.0d terms" },
          { label: "Bank Inflows (Credits)", value: fmtCurrency(ex.bank_credits, 0) },
          { label: "Bank Outflows (Debits)", value: fmtCurrency(ex.bank_debits, 0) }
        ]) +
        `<div class="two-col wide-left">
          <div class="panel-card"><div id="chart-fin-trend" class="chart-box"></div></div>
          <div class="panel-card"><div id="chart-fin-exp" class="chart-box"></div></div>
        </div>
        <div class="two-col">
          ${renderTableCard("fin-tb", "General Ledger Trial Balance Summary (By Account Type)", d.trial_balance, { currencyCols: ["total_debit", "total_credit", "net_balance"], searchable: false })}
          ${renderTableCard("fin-bgt", "Approved Annual Budgets (Overlapping Fiscal Years)", d.budget_by_year, { currencyCols: ["approved_budget"], searchable: false })}
        </div>` +
        renderAnomaliesCard("fin-anomalies", "GL Revenue Period Outliers", d.anomalies) +
        renderTableCard("fin-ar", "Open / Partially Settled Customer Invoices (AR Collections Queue)", filterRows(d.open_ar_page), {
          currencyCols: ["invoice_amount", "open_amount"],
          pageSize: 15,
          totalCountOverride: d.open_ar_total
        }) +
        renderAiPanel("finance", d, wsMeta.title);
    }

    // Cross-Functional Intelligence
    const cf = snap.cross_functional;
    const p2m = cf.p2m || {};
    const i2wc = cf.i2wc || {};
    const w2pRows = filterRows(cf.w2p).map((r) => ({
      plant_code: r.plant_code,
      plant_name: r.plant_name,
      plant_type: r.plant_type,
      attendance_rate_pct: r.attendance_rate_pct,
      overtime_hours: r.overtime_hours,
      good_qty: r.good_qty,
      mfg_reject_pct: r.mfg_reject_pct,
      output_per_present_shift: r.output_per_present_shift,
      quality_loss: r.quality_loss
    }));

    const hypCards = (cf.patterns && cf.patterns.length)
      ? `<div class="two-col">${cf.patterns.map((p) => {
          const cls = { High: "pill-red", Medium: "pill-amber", Info: "pill-blue" }[p.severity] || "pill-blue";
          return `
            <div class="alert-card">
              <div><span class="pill ${cls}">${escapeHtml(p.severity)}</span> <strong>${escapeHtml(p.title)}</strong></div>
              <p><strong>Fact:</strong> ${escapeHtml(p.observed_fact)}</p>
              <p class="meta"><strong>Hypothesis:</strong> ${escapeHtml(p.hypothesis)}</p>
              <div class="meta" style="color:${t.gold};margin-top:0.25rem;"><strong>Domains:</strong> ${escapeHtml((p.domains || []).join(", "))}</div>
            </div>
          `;
        }).join("")}</div>`
      : `<div class="empty-state">No cross-domain divergence flags triggered.</div>`;

    const tabButtons = WORKFLOW_TABS.map((wt) => {
      const sel = wt.id === state.workflowTabId;
      return `<button type="button" role="tab" id="tab-${wt.id}" aria-selected="${sel}" tabindex="${sel ? "0" : "-1"}" data-wf-tab="${wt.id}">${escapeHtml(wt.label)}</button>`;
    }).join("");

    const panelAttr = (id) => id === state.workflowTabId ? 'tabindex="0"' : 'hidden="until-found"';

    return header +
      renderMiniMetrics([
        { label: "P2P GR Reject Rate", value: fmtPct(cf.p2p.gr_reject_pct, 3) },
        { label: "Run-Time Variance vs Std", value: `${Number(p2m.run_var_pct || 0) >= 0 ? "+" : ""}${Number(p2m.run_var_pct || 0).toFixed(2)}%` },
        { label: "BOM Consumption Variance", value: `${Number(p2m.cons_variance_pct || 0) >= 0 ? "+" : ""}${Number(p2m.cons_variance_pct || 0).toFixed(2)}%` },
        { label: "Unbilled Shipments", value: fmtPct(cf.o2c.unbilled_pct, 2) },
        { label: "Cost of Poor Quality (COPQ)", value: fmtCurrency(cf.q2p.total_copq, 0), sub: `${Number(cf.q2p.copq_pct_revenue || 0).toFixed(2)}% of revenue` },
        { label: "Cash Conversion Cycle", value: `${Number(i2wc.ccc_days || 0).toFixed(1)} days`, sub: `DIO ${Number(i2wc.dio_days || 0).toFixed(1)}d` }
      ]) +
      `<div class="panel-card">
        <div class="wf-tablist" role="tablist" aria-label="Cross-Functional Analytical Workflows">${tabButtons}</div>

        <div role="tabpanel" aria-labelledby="tab-wf-a" data-wf-panel="wf-a" ${panelAttr("wf-a")}>
          <div class="wf-tabpanel-inner">
            <div class="two-col">
              <div><div id="chart-cf-p2p" class="chart-box"></div></div>
              <div>${renderTableCard("cf-p2p-tbl", "Procure-to-Pay Stage Reconciliation", cf.p2p.stages, { currencyCols: ["value_usd"], intCols: ["units"], searchable: false })}</div>
            </div>
          </div>
        </div>

        <div role="tabpanel" aria-labelledby="tab-wf-b" data-wf-panel="wf-b" ${panelAttr("wf-b")}>
          <div class="wf-tabpanel-inner">
            ${renderMiniMetrics([
              { label: "Planned -> Released", value: fmtInt(p2m.released_qty), sub: `of ${fmtInt(p2m.planned_qty)}` },
              { label: "Good vs Rejected", value: fmtInt(p2m.good_qty), sub: `${fmtInt(p2m.rejected_qty)} rejected` },
              { label: "BOM Expected vs Actual", value: fmtInt(p2m.actual_consumed_qty), sub: `${Number(p2m.cons_variance_pct || 0).toFixed(2)}% vs req` },
              { label: "Unplanned Downtime", value: `${Number(p2m.unplanned_dt_hours || 0).toFixed(1)} hrs`, sub: `Run Var: ${Number(p2m.run_var_pct || 0).toFixed(2)}%` }
            ])}
            <div id="chart-cf-p2m" class="chart-box"></div>
          </div>
        </div>

        <div role="tabpanel" aria-labelledby="tab-wf-c" data-wf-panel="wf-c" ${panelAttr("wf-c")}>
          <div class="wf-tabpanel-inner">
            <div class="two-col">
              <div><div id="chart-cf-o2c" class="chart-box"></div></div>
              <div>${renderTableCard("cf-o2c-tbl", "Order-to-Cash Stage Reconciliation", cf.o2c.stages, { currencyCols: ["value_usd"], intCols: ["units"], searchable: false })}</div>
            </div>
          </div>
        </div>

        <div role="tabpanel" aria-labelledby="tab-wf-d" data-wf-panel="wf-d" ${panelAttr("wf-d")}>
          <div class="wf-tabpanel-inner">
            <div class="two-col">
              <div><div id="chart-cf-q2p" class="chart-box"></div></div>
              <div>${renderTableCard("cf-q2p-tbl", "Financial Impact of Quality & Returns", cf.q2p.breakdown, { currencyCols: ["cost_usd"], searchable: false })}</div>
            </div>
          </div>
        </div>

        <div role="tabpanel" aria-labelledby="tab-wf-e" data-wf-panel="wf-e" ${panelAttr("wf-e")}>
          <div class="wf-tabpanel-inner">
            ${renderMiniMetrics([
              { label: "DIO (Inventory Holding)", value: `${Number(i2wc.dio_days || 0).toFixed(1)} days`, sub: `Stock ${fmtCurrency(i2wc.inventory_value, 0)}` },
              { label: "AR Settlement (DSO Proxy)", value: `${Number(i2wc.ar_settlement_days || 0).toFixed(1)} days`, sub: `Open AR ratio ${Number(i2wc.dso_open_days || 0).toFixed(1)}d` },
              { label: "AP Settlement (DPO Proxy)", value: `${Number(i2wc.ap_settlement_days || 0).toFixed(1)} days`, sub: `Open AP ratio ${Number(i2wc.dpo_open_days || 0).toFixed(1)}d` },
              { label: "Cash Conversion Cycle", value: `${Number(i2wc.ccc_days || 0).toFixed(1)} days`, sub: "DIO + AR Days - AP Days" }
            ])}
            <div id="chart-cf-i2wc" class="chart-box"></div>
          </div>
        </div>

        <div role="tabpanel" aria-labelledby="tab-wf-f" data-wf-panel="wf-f" ${panelAttr("wf-f")}>
          <div class="wf-tabpanel-inner">
            <div class="two-col">
              <div><div id="chart-cf-w2p-1" class="chart-box"></div></div>
              <div><div id="chart-cf-w2p-2" class="chart-box"></div></div>
            </div>
            ${renderTableCard("cf-w2p-tbl", "Cross-Functional Plant Matrix (Workforce + Manufacturing + Quality)", w2pRows, {
              currencyCols: ["quality_loss"],
              pctCols: ["attendance_rate_pct", "mfg_reject_pct"],
              intCols: ["good_qty"],
              pageSize: 40
            })}
          </div>
        </div>
      </div>` +
      renderTableCard("cf-corr", "Cross-Workflow Statistical Correlation Tests (Correlation != Causation)", cf.correlations, { searchable: false }) +
      `<div class="panel-card"><div class="section-title">Evidence-Backed Investigation Hypotheses</div>${hypCards}</div>` +
      renderAiPanel("cross_functional", cf, wsMeta.title);
  }

  function renderWorkspaceCharts(wsId, snap) {
    const t = getThemeTokens();
    if (wsId === "executive") {
      const tr = snap.executive.trend || [];
      drawChart("chart-exec-trend", [
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.revenue), name: "Invoiced Revenue", marker: { color: t.palette[0] } },
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.proc_spend), name: "Procurement Spend", marker: { color: t.palette[1] } },
        { type: "scatter", x: tr.map((r) => r.period), y: tr.map((r) => r.quality_loss), name: "Scrap & Rework ($)", yaxis: "y2", line: { color: t.gold, width: 2.5 } }
      ], plotLayout("Enterprise Revenue vs. Procurement Spend & Quality Loss", 360, {
        barmode: "group",
        yaxis: { title: "USD", gridcolor: t.grid },
        yaxis2: { title: "Quality Loss (USD)", overlaying: "y", side: "right", showgrid: false }
      }));
    } else if (wsId === "organisation") {
      const d = snap.organisation;
      const tr = d.trend || [];
      drawChart("chart-org-trend", [
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.overtime_hours), name: "Overtime Hours", marker: { color: t.palette[1] } },
        { type: "scatter", x: tr.map((r) => r.period), y: tr.map((r) => r.attendance_rate), name: "Attendance %", yaxis: "y2", line: { color: t.gold, width: 2.5 } }
      ], plotLayout("Attendance Rate vs. Overtime Hours Trend", 340, {
        yaxis: { title: "Overtime Hours", gridcolor: t.grid },
        yaxis2: { title: "Attendance %", overlaying: "y", side: "right", showgrid: false, range: [95, 100.5] }
      }));
      const dept = d.by_department || [];
      drawChart("chart-org-dept", [
        { type: "bar", orientation: "h", x: dept.map((r) => r.overtime_hours), y: dept.map((r) => r.department_type), marker: { color: t.palette[0] } }
      ], plotLayout("Overtime Hours by Department", 340, {
        yaxis: { autorange: "reversed", gridcolor: t.grid },
        xaxis: { title: "Overtime Hours", gridcolor: t.grid }
      }));
      const sh = d.by_shift || [];
      drawChart("chart-org-shift", [
        { type: "bar", x: sh.map((r) => r.shift_name), y: sh.map((r) => r.overtime_hours), marker: { color: t.palette[1] }, text: sh.map((r) => `${Number(r.attendance_rate || 0).toFixed(2)}%`), textposition: "auto" }
      ], plotLayout("Overtime Hours by Shift", 295, {
        xaxis: { title: "Shift" },
        yaxis: { title: "Overtime Hours", gridcolor: t.grid }
      }));
    } else if (wsId === "product") {
      const d = snap.product;
      const cat = filterRows(d.by_category || []);
      drawChart("chart-prod-cat", [
        { type: "bar", x: cat.map((r) => r.category_name), y: cat.map((r) => r.make_count), name: "Make (Assemblies)", marker: { color: t.palette[0] } },
        { type: "bar", x: cat.map((r) => r.category_name), y: cat.map((r) => r.buy_count), name: "Buy (Components)", marker: { color: t.palette[1] } }
      ], plotLayout("Top Product Categories (Make vs. Buy)", 360, { barmode: "stack", xaxis: { tickangle: -35 }, yaxis: { title: "SKU Count", gridcolor: t.grid } }));
      const top = filterRows(d.top_revenue_products || []);
      drawChart("chart-prod-top", [
        { type: "bar", orientation: "h", x: top.map((r) => r.revenue_usd), y: top.map((r) => r.product_code), text: top.map((r) => r.product_name), marker: { color: t.palette[1] } }
      ], plotLayout("Top Revenue-Generating Products", 360, { yaxis: { autorange: "reversed", gridcolor: t.grid }, xaxis: { title: "Invoiced Revenue (USD)", gridcolor: t.grid } }));
    } else if (wsId === "procurement") {
      const d = snap.procurement;
      const tr = d.trend || [];
      drawChart("chart-proc-trend", [
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.spend), name: "PO Net Spend ($)", marker: { color: t.palette[0] } },
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.invoiced_amount), name: "Invoiced ($)", marker: { color: t.palette[2] } },
        { type: "scatter", x: tr.map((r) => r.period), y: tr.map((r) => r.gr_reject_pct), name: "GR Reject %", yaxis: "y2", line: { color: t.gold, width: 2.4 } }
      ], plotLayout("Procurement Spend vs. Invoicing & GR Rejection Rate", 350, {
        barmode: "group",
        yaxis: { title: "USD", gridcolor: t.grid },
        yaxis2: { title: "GR Reject %", overlaying: "y", side: "right", showgrid: false }
      }));
      const risk = d.risk_mix || [];
      const riskColors = { Low: t.green, Medium: t.amber, High: t.red };
      drawChart("chart-proc-risk", [
        { type: "bar", x: risk.map((r) => r.risk_rating), y: risk.map((r) => r.suppliers), marker: { color: risk.map((r) => riskColors[r.risk_rating] || t.palette[0]) } }
      ], plotLayout("Approved Supplier Base by Risk Rating", 350, { xaxis: { title: "Risk Rating" }, yaxis: { title: "Suppliers", gridcolor: t.grid } }));
      const ret = d.returns_by_reason || [];
      drawChart("chart-proc-ret", [
        { type: "bar", x: ret.map((r) => r.return_reason), y: ret.map((r) => r.return_value), marker: { color: t.palette } }
      ], plotLayout("Purchase Return Value by Reason", 260, { xaxis: { title: "Return Reason" }, yaxis: { title: "Return Value (USD)", gridcolor: t.grid } }));
    } else if (wsId === "inventory") {
      const d = snap.inventory;
      const tr = d.trend || [];
      drawChart("chart-inv-trend", [
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.inflows), name: "Stock Inflows (Units)", marker: { color: t.palette[1] } },
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.outflows), name: "Stock Outflows (Units)", marker: { color: t.palette[3] } },
        { type: "scatter", x: tr.map((r) => r.period), y: tr.map((r) => r.net_change), name: "Net Change", line: { color: t.gold, width: 2.2 } }
      ], plotLayout("Inventory Movement Ledger (Inflows vs. Outflows)", 350, { barmode: "group", yaxis: { title: "Units", gridcolor: t.grid } }));
      const wh = d.by_warehouse_type || [];
      drawChart("chart-inv-wh", [
        { type: "bar", x: wh.map((r) => r.warehouse_type), y: wh.map((r) => r.est_value_usd), marker: { color: t.palette } }
      ], plotLayout("Closing Inventory Value by Warehouse Type", 350, { xaxis: { title: "Warehouse Type" }, yaxis: { title: "Estimated Value (USD)", gridcolor: t.grid } }));
    } else if (wsId === "manufacturing") {
      const d = snap.manufacturing;
      const tr = d.trend || [];
      drawChart("chart-mfg-trend", [
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.good_qty), name: "Good Output (Units)", marker: { color: t.palette[0] } },
        { type: "scatter", x: tr.map((r) => r.period), y: tr.map((r) => r.yield_pct), name: "Yield %", yaxis: "y2", line: { color: t.gold, width: 2.5 } }
      ], plotLayout("Production Output Volume vs. Yield Rate", 350, {
        yaxis: { title: "Good Units", gridcolor: t.grid },
        yaxis2: { title: "Yield %", overlaying: "y", side: "right", showgrid: false, range: [95, 100.2] }
      }));
      const dt = d.downtime_breakdown || [];
      const planned = dt.filter((r) => r.is_planned);
      const unplanned = dt.filter((r) => !r.is_planned);
      drawChart("chart-mfg-dt", [
        { type: "bar", x: planned.map((r) => r.downtime_category), y: planned.map((r) => r.downtime_hours), name: "Planned", marker: { color: t.palette[1] } },
        { type: "bar", x: unplanned.map((r) => r.downtime_category), y: unplanned.map((r) => r.downtime_hours), name: "Unplanned", marker: { color: t.red } }
      ], plotLayout("Machine Downtime (Planned vs. Unplanned)", 350, { barmode: "stack", xaxis: { title: "Category" }, yaxis: { title: "Hours", gridcolor: t.grid } }));
      const plTop = filterRows(d.by_plant || []).slice(0, 12);
      drawChart("chart-mfg-rej", [
        { type: "bar", orientation: "h", x: plTop.map((r) => r.reject_rate_pct), y: plTop.map((r) => r.plant_code), marker: { color: t.palette[0] } }
      ], plotLayout("Highest Rejection-Rate Plants", 340, { yaxis: { autorange: "reversed", gridcolor: t.grid }, xaxis: { title: "Rejection Rate (%)", gridcolor: t.grid } }));
      const plSr = filterRows(d.by_plant || []).slice().sort((a, b) => (b.scrap_rework_cost || 0) - (a.scrap_rework_cost || 0)).slice(0, 12);
      drawChart("chart-mfg-sr", [
        { type: "bar", orientation: "h", x: plSr.map((r) => r.scrap_rework_cost), y: plSr.map((r) => r.plant_code), marker: { color: t.palette[4] } }
      ], plotLayout("Highest Scrap & Rework Cost Plants", 340, { yaxis: { autorange: "reversed", gridcolor: t.grid }, xaxis: { title: "Scrap & Rework Cost (USD)", gridcolor: t.grid } }));
    } else if (wsId === "quality") {
      const d = snap.quality;
      const tr = d.trend || [];
      drawChart("chart-qual-trend", [
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.inspections), name: "Inspections", marker: { color: t.palette[1] } },
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.fail_count), name: "Failed Lots", marker: { color: t.red } },
        { type: "scatter", x: tr.map((r) => r.period), y: tr.map((r) => r.pass_rate_pct), name: "Pass Rate %", yaxis: "y2", line: { color: t.gold, width: 2.5 } }
      ], plotLayout("Inspection Volume vs. Pass Rate Trend", 350, {
        barmode: "overlay",
        yaxis: { title: "Inspection Lots", gridcolor: t.grid },
        yaxis2: { title: "Pass Rate %", overlaying: "y", side: "right", showgrid: false, range: [60, 100] }
      }));
      const disp = d.dispositions || [];
      drawChart("chart-qual-disp", [
        { type: "bar", x: disp.map((r) => r.disposition_type), y: disp.map((r) => r.est_cost_usd), marker: { color: t.palette } }
      ], plotLayout("Nonconformance Dispositions & Estimated Cost", 350, { xaxis: { title: "Disposition" }, yaxis: { title: "Estimated Cost (USD)", gridcolor: t.grid } }));
      const cc = d.complaints_by_category || [];
      drawChart("chart-qual-comp", [
        { type: "bar", x: cc.map((r) => `${r.complaint_category} (${r.severity})`), y: cc.map((r) => r.resolution_cost), marker: { color: t.palette[1] } }
      ], plotLayout("Warranty Resolution Cost by Category & Severity", 290, { xaxis: { tickangle: -20 }, yaxis: { title: "Warranty Cost (USD)", gridcolor: t.grid } }));
    } else if (wsId === "sales") {
      const d = snap.sales;
      const tr = d.trend || [];
      drawChart("chart-sales-trend", [
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.order_intake), name: "Order Intake", marker: { color: t.palette[0] } },
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.shipped_value), name: "Shipped Value", marker: { color: t.palette[2] } },
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.invoiced_revenue), name: "Invoiced Revenue", marker: { color: t.gold } }
      ], plotLayout("Order Intake vs. Shipped Value vs. Invoiced Revenue", 350, { barmode: "group", yaxis: { title: "USD", gridcolor: t.grid } }));
      const seg = d.by_segment || [];
      drawChart("chart-sales-seg", [
        { type: "bar", x: seg.map((r) => r.customer_type), y: seg.map((r) => r.invoiced_revenue), marker: { color: t.palette } }
      ], plotLayout("Invoiced Revenue by Customer Segment", 350, { xaxis: { title: "Customer Segment" }, yaxis: { title: "Invoiced Revenue (USD)", gridcolor: t.grid } }));
    } else if (wsId === "finance") {
      const d = snap.finance;
      const tr = d.trend || [];
      drawChart("chart-fin-trend", [
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.gl_revenue), name: "GL Revenue", marker: { color: t.palette[0] } },
        { type: "bar", x: tr.map((r) => r.period), y: tr.map((r) => r.ap_bills_posted), name: "AP Bills Posted", marker: { color: t.palette[1] } },
        { type: "scatter", x: tr.map((r) => r.period), y: tr.map((r) => r.gl_expense), name: "Operating & Depr. Expense", line: { color: t.gold, width: 2.5 } }
      ], plotLayout("GL Revenue, AP Bills Posted & Operating/Depreciation Expense", 350, { barmode: "group", yaxis: { title: "USD", gridcolor: t.grid } }));
      const exp = d.expenses_by_category || [];
      drawChart("chart-fin-exp", [
        { type: "bar", x: exp.map((r) => r.expense_category), y: exp.map((r) => r.amount_usd), marker: { color: t.palette } }
      ], plotLayout("Paid Operating Expenses by Category", 350, { xaxis: { title: "Expense Category" }, yaxis: { title: "Amount (USD)", gridcolor: t.grid } }));
    } else if (wsId === "cross_functional") {
      const cf = snap.cross_functional;
      const p2p = cf.p2p.stages || [];
      drawChart("chart-cf-p2p", [
        { type: "bar", x: p2p.map((r) => r.stage), y: p2p.map((r) => r.value_usd), marker: { color: t.palette[0] } }
      ], plotLayout("Workflow A: Procure-to-Pay Value Funnel", 320, { yaxis: { title: "USD Value", gridcolor: t.grid } }));

      const mc = cf.monthly_cross || [];
      drawChart("chart-cf-p2m", [
        { type: "bar", x: mc.map((r) => r.period), y: mc.map((r) => r.proc_spend), name: "Procurement Spend ($)", marker: { color: t.palette[1] } },
        { type: "scatter", x: mc.map((r) => r.period), y: mc.map((r) => r.good_qty), name: "Good Output (Units)", yaxis: "y2", line: { color: t.gold, width: 2.5 } }
      ], plotLayout("Workflow B: Upstream Procurement Spend vs. Production Output", 320, {
        yaxis: { title: "Procurement Spend ($)", gridcolor: t.grid },
        yaxis2: { title: "Good Output Units", overlaying: "y", side: "right", showgrid: false }
      }));

      const o2c = cf.o2c.stages || [];
      drawChart("chart-cf-o2c", [
        { type: "bar", x: o2c.map((r) => r.stage), y: o2c.map((r) => r.value_usd), marker: { color: t.palette[1] } }
      ], plotLayout("Workflow C: Order-to-Cash Realization Funnel", 320, { yaxis: { title: "USD Value", gridcolor: t.grid } }));

      const qdf = cf.q2p.breakdown || [];
      drawChart("chart-cf-q2p", [
        { type: "bar", x: qdf.map((r) => r.cost_component), y: qdf.map((r) => r.cost_usd), marker: { color: t.palette } }
      ], plotLayout("Workflow D: Cost of Poor Quality (COPQ) Breakdown", 320, { yaxis: { title: "Cost (USD)", gridcolor: t.grid } }));

      const i2wc = cf.i2wc || {};
      drawChart("chart-cf-i2wc", [
        {
          type: "bar",
          x: ["Days Inventory Outstanding (DIO)", "AR Settlement Days", "AP Settlement Days (-)", "Net Cash Conversion Cycle (CCC)"],
          y: [Number(i2wc.dio_days || 0), Number(i2wc.ar_settlement_days || 0), -Number(i2wc.ap_settlement_days || 0), Number(i2wc.ccc_days || 0)],
          marker: { color: t.palette.slice(0, 4) }
        }
      ], plotLayout("Workflow E: Cash Conversion Cycle Decomposition", 310, { yaxis: { title: "Days", gridcolor: t.grid } }));

      const w2p = filterRows(cf.w2p || []);
      drawChart("chart-cf-w2p-1", [
        {
          type: "scatter",
          mode: "markers",
          x: w2p.map((r) => r.overtime_hours),
          y: w2p.map((r) => r.good_qty),
          text: w2p.map((r) => `${r.plant_code} (${r.plant_type})`),
          marker: { size: 11, color: t.palette[1], opacity: 0.85 }
        }
      ], plotLayout("Workflow F: Plant Overtime Hours vs. Production Output", 340, { xaxis: { title: "Overtime Hours", gridcolor: t.grid }, yaxis: { title: "Good Production Output (Units)", gridcolor: t.grid } }));

      drawChart("chart-cf-w2p-2", [
        {
          type: "scatter",
          mode: "markers",
          x: w2p.map((r) => r.unplanned_dt_hours),
          y: w2p.map((r) => r.mfg_reject_pct),
          text: w2p.map((r) => `${r.plant_code} (${r.plant_type})`),
          marker: { size: 11, color: t.red, opacity: 0.85 }
        }
      ], plotLayout("Unplanned Downtime vs. Rejection Rate by Plant", 340, { xaxis: { title: "Unplanned Downtime (Hours)", gridcolor: t.grid }, yaxis: { title: "Rejection Rate (%)", gridcolor: t.grid } }));
    }
  }

  function activateWorkflowTab(tabId, focusTab = false) {
    state.workflowTabId = tabId;
    const tabs = document.querySelectorAll('[role="tab"][data-wf-tab]');
    const panels = document.querySelectorAll('[role="tabpanel"][data-wf-panel]');
    tabs.forEach((tab) => {
      const selected = tab.dataset.wfTab === tabId;
      tab.setAttribute("aria-selected", selected ? "true" : "false");
      tab.tabIndex = selected ? 0 : -1;
      if (selected) {
        tab.scrollIntoView({ block: "nearest", inline: "nearest" });
        if (focusTab) tab.focus();
      }
    });
    panels.forEach((panel) => {
      const selected = panel.dataset.wfPanel === tabId;
      if (selected) {
        panel.removeAttribute("hidden");
        panel.tabIndex = 0;
      } else {
        panel.setAttribute("hidden", "until-found");
        panel.removeAttribute("tabindex");
      }
    });
    window.dispatchEvent(new Event("resize"));
  }

  function wireWorkspaceEvents(snap) {
    const root = document.getElementById("workspace-root");
    if (!root) return;

    root.querySelectorAll("[data-table-prev]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.tablePrev;
        const ts = state.tableState.get(id);
        if (ts && ts.page > 1) {
          ts.page -= 1;
          renderActiveWorkspace();
        }
      });
    });

    root.querySelectorAll("[data-table-next]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.tableNext;
        const ts = state.tableState.get(id);
        if (ts) {
          ts.page += 1;
          renderActiveWorkspace();
        }
      });
    });

    root.querySelectorAll("[data-table-search]").forEach((inp) => {
      inp.addEventListener("input", () => {
        const id = inp.dataset.tableSearch;
        const pos = inp.selectionStart;
        state.tableState.set(id, { page: 1, query: inp.value });
        renderActiveWorkspace();
        const nextInp = document.querySelector(`[data-table-search="${CSS.escape(id)}"]`);
        if (nextInp) {
          nextInp.focus();
          if (pos !== null) nextInp.setSelectionRange(pos, pos);
        }
      });
    });

    const wfTabs = Array.from(root.querySelectorAll('[role="tab"][data-wf-tab]'));
    wfTabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => activateWorkflowTab(tab.dataset.wfTab));
      tab.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") {
          e.preventDefault();
          activateWorkflowTab(wfTabs[(idx + 1) % wfTabs.length].dataset.wfTab, true);
        } else if (e.key === "ArrowLeft") {
          e.preventDefault();
          activateWorkflowTab(wfTabs[(idx - 1 + wfTabs.length) % wfTabs.length].dataset.wfTab, true);
        } else if (e.key === "Home") {
          e.preventDefault();
          activateWorkflowTab(wfTabs[0].dataset.wfTab, true);
        } else if (e.key === "End") {
          e.preventDefault();
          activateWorkflowTab(wfTabs[wfTabs.length - 1].dataset.wfTab, true);
        }
      });
    });

    root.querySelectorAll('[role="tabpanel"][data-wf-panel]').forEach((panel) => {
      panel.addEventListener("beforematch", () => {
        activateWorkflowTab(panel.dataset.wfPanel);
      });
    });

    root.querySelectorAll("[data-qa-form]").forEach((form) => {
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        const wsKey = form.dataset.qaForm;
        const input = form.querySelector('input[name="question"]');
        const q = input ? input.value.trim() : "";
        if (!q) return;
        const wsMeta = WORKSPACES.find((w) => w.id === wsKey) || WORKSPACES[0];
        const wsData = snap[wsKey];
        const aHtml = answerOfflineQuestion(q, wsData, wsMeta.title);
        const list = state.qaHistory.get(wsKey) || [];
        list.unshift({ q, aHtml });
        state.qaHistory.set(wsKey, list.slice(0, 5));
        renderActiveWorkspace();
      });
    });
  }

  function renderWorkspaceNav() {
    const nav = document.getElementById("workspace-nav");
    if (!nav) return;
    nav.innerHTML = WORKSPACES.map((w) => {
      const current = w.id === state.workspaceId ? ' aria-current="page"' : "";
      return `<button type="button" data-ws-id="${escapeHtml(w.id)}"${current}>${escapeHtml(w.label)}</button>`;
    }).join("");
    nav.querySelectorAll("button[data-ws-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.workspaceId = btn.dataset.wsId;
        renderWorkspaceNav();
        renderActiveWorkspace();
      });
    });
  }

  async function loadSnapshot(presetId) {
    if (state.snapshots.has(presetId)) return state.snapshots.get(presetId);
    const res = await fetch(`./data/snapshot_${encodeURIComponent(presetId)}.json`);
    if (!res.ok) throw new Error(`Failed to load snapshot_${presetId}.json (${res.status})`);
    const json = await res.json();
    state.snapshots.set(presetId, json);
    return json;
  }

  async function renderActiveWorkspace() {
    const root = document.getElementById("workspace-root");
    const badge = document.getElementById("scope-badge");
    if (!root) return;
    try {
      const snap = await loadSnapshot(state.presetId);
      if (badge) badge.textContent = buildScopeLabel(snap);
      root.innerHTML = renderWorkspaceHtml(state.workspaceId, snap);
      wireWorkspaceEvents(snap);
      renderWorkspaceCharts(state.workspaceId, snap);
    } catch (err) {
      root.innerHTML = `<div class="panel-card"><div class="empty-state">Unable to load analytical snapshot: ${escapeHtml(err.message)}</div></div>`;
    }
  }

  function populateSidebar() {
    const meta = state.meta;
    const presetEl = document.getElementById("preset-select");
    const entityEl = document.getElementById("entity-select");
    const plantEl = document.getElementById("plant-select");
    const catEl = document.getElementById("category-select");
    const tsEl = document.getElementById("export-timestamp");

    presetEl.innerHTML = meta.presets.map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.label)}</option>`).join("");
    presetEl.value = state.presetId;

    entityEl.innerHTML = `<option value="">All Entities (${meta.entities.length})</option>` +
      meta.entities.map((e) => `<option value="${escapeHtml(e.legal_entity_id)}">${escapeHtml(e.entity_code)} — ${escapeHtml(e.entity_name)}</option>`).join("");

    const syncPlants = () => {
      const validPlants = state.entityId
        ? meta.plants.filter((p) => String(p.legal_entity_id) === state.entityId)
        : meta.plants;
      plantEl.innerHTML = `<option value="">All Plants (${validPlants.length})</option>` +
        validPlants.map((p) => `<option value="${escapeHtml(p.plant_id)}">${escapeHtml(p.plant_code)} — ${escapeHtml(p.plant_name)}</option>`).join("");
      if (!validPlants.some((p) => String(p.plant_id) === state.plantId)) {
        state.plantId = "";
      }
      plantEl.value = state.plantId;
    };
    syncPlants();

    catEl.innerHTML = `<option value="">All Categories (${meta.categories.length})</option>` +
      meta.categories.map((c) => `<option value="${escapeHtml(c.category_id)}">${escapeHtml(c.category_name)}</option>`).join("");

    if (tsEl) tsEl.textContent = `Snapshot exported: ${meta.generated_utc}`;

    presetEl.addEventListener("change", () => {
      state.presetId = presetEl.value;
      renderActiveWorkspace();
    });
    entityEl.addEventListener("change", () => {
      state.entityId = entityEl.value;
      syncPlants();
      renderActiveWorkspace();
    });
    plantEl.addEventListener("change", () => {
      state.plantId = plantEl.value;
      renderActiveWorkspace();
    });
    catEl.addEventListener("change", () => {
      state.categoryId = catEl.value;
      renderActiveWorkspace();
    });

    document.getElementById("reset-filters-btn").addEventListener("click", () => {
      state.presetId = "full";
      state.entityId = "";
      state.plantId = "";
      state.categoryId = "";
      presetEl.value = "full";
      entityEl.value = "";
      catEl.value = "";
      syncPlants();
      renderActiveWorkspace();
    });
  }

  async function init() {
    document.getElementById("theme-toggle").addEventListener("click", toggleColorScheme);
    window.addEventListener("storage", (e) => {
      if (e.key === "color-scheme") {
        const meta = document.querySelector('meta[name="color-scheme"]');
        if (meta) meta.content = e.newValue ?? "light dark";
        renderActiveWorkspace();
      }
    });
    colorMedia.addEventListener("change", () => renderActiveWorkspace());

    const res = await fetch("./data/meta.json");
    if (!res.ok) throw new Error(`Failed to load data/meta.json (${res.status})`);
    state.meta = await res.json();

    populateSidebar();
    renderWorkspaceNav();
    await renderActiveWorkspace();
  }

  document.addEventListener("DOMContentLoaded", () => {
    init().catch((err) => {
      const root = document.getElementById("workspace-root");
      if (root) {
        root.innerHTML = `<div class="panel-card"><div class="empty-state">Initialization error: ${escapeHtml(err.message)}</div></div>`;
      }
    });
  });
})();
