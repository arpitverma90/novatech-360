"""Reusable institutional financial terminal themes (Light Institutional default + Dark Terminal)."""

from __future__ import annotations

from dataclasses import dataclass
import plotly.graph_objects as go


@dataclass(frozen=True)
class ThemeTokens:
    """Reusable theme design tokens."""

    name: str
    bg_primary: str
    bg_card: str
    bg_card_alt: str
    sidebar_bg: str
    sidebar_text: str
    sidebar_muted: str
    sidebar_border: str
    text_primary: str
    text_secondary: str
    accent_primary: str
    accent_light: str
    accent_gold: str
    accent_gold_bg: str
    border_color: str
    shadow: str
    table_header_bg: str
    table_header_text: str
    table_row_even: str
    table_row_odd: str
    status_green: str
    status_green_bg: str
    status_amber: str
    status_amber_bg: str
    status_red: str
    status_red_bg: str
    chart_palette: tuple[str, ...]
    chart_grid: str
    plotly_template: str


LIGHT_INSTITUTIONAL_THEME = ThemeTokens(
    name="Light Institutional",
    bg_primary="#F5F6F8",
    bg_card="#FFFFFF",
    bg_card_alt="#F8FAFC",
    sidebar_bg="#172B4D",
    sidebar_text="#F8FAFC",
    sidebar_muted="#B8C4D9",
    sidebar_border="#253D66",
    text_primary="#172B4D",
    text_secondary="#65758B",
    accent_primary="#2878C8",
    accent_light="#EBF3FB",
    accent_gold="#D5A63C",
    accent_gold_bg="#FDF8EA",
    border_color="#DFE3EB",
    shadow="0 1px 3px rgba(23, 43, 77, 0.06)",
    table_header_bg="#172B4D",
    table_header_text="#FFFFFF",
    table_row_even="#FFFFFF",
    table_row_odd="#F4F6FA",
    status_green="#15803D",
    status_green_bg="#ECFDF3",
    status_amber="#B45309",
    status_amber_bg="#FFFBEB",
    status_red="#B91C1C",
    status_red_bg="#FEF2F2",
    chart_palette=("#172B4D", "#2878C8", "#5B9BD5", "#8BB8E8", "#D5A63C", "#65758B"),
    chart_grid="#E5E9F0",
    plotly_template="plotly_white",
)

DARK_TERMINAL_THEME = ThemeTokens(
    name="Premium Dark Terminal",
    bg_primary="#0B1220",
    bg_card="#111C33",
    bg_card_alt="#16233B",
    sidebar_bg="#080E1A",
    sidebar_text="#E2E8F0",
    sidebar_muted="#94A3B8",
    sidebar_border="#1E293B",
    text_primary="#E2E8F0",
    text_secondary="#94A3B8",
    accent_primary="#3B82F6",
    accent_light="#172554",
    accent_gold="#E5B84B",
    accent_gold_bg="#2B2310",
    border_color="#1E2D4A",
    shadow="0 2px 6px rgba(0, 0, 0, 0.35)",
    table_header_bg="#0F172A",
    table_header_text="#E2E8F0",
    table_row_even="#111C33",
    table_row_odd="#16233B",
    status_green="#22C55E",
    status_green_bg="#0B291A",
    status_amber="#F59E0B",
    status_amber_bg="#2A1D08",
    status_red="#EF4444",
    status_red_bg="#2C1013",
    chart_palette=("#60A5FA", "#3B82F6", "#93C5FD", "#1D4ED8", "#E5B84B", "#94A3B8"),
    chart_grid="#1E2D4A",
    plotly_template="plotly_dark",
)


def get_theme(theme_key: str) -> ThemeTokens:
    """Return ThemeTokens for 'Light Institutional' or 'Premium Dark Terminal'."""
    if theme_key == "Premium Dark Terminal":
        return DARK_TERMINAL_THEME
    return LIGHT_INSTITUTIONAL_THEME


def build_theme_css(t: ThemeTokens) -> str:
    """Generate clean institutional CSS using reusable CSS variables."""
    return f"""
<style>
:root {{
    --bg-primary: {t.bg_primary};
    --bg-card: {t.bg_card};
    --bg-card-alt: {t.bg_card_alt};
    --sidebar-bg: {t.sidebar_bg};
    --sidebar-text: {t.sidebar_text};
    --sidebar-muted: {t.sidebar_muted};
    --sidebar-border: {t.sidebar_border};
    --text-primary: {t.text_primary};
    --text-secondary: {t.text_secondary};
    --accent-primary: {t.accent_primary};
    --accent-light: {t.accent_light};
    --accent-gold: {t.accent_gold};
    --accent-gold-bg: {t.accent_gold_bg};
    --border-color: {t.border_color};
    --shadow-card: {t.shadow};
    --tbl-hdr-bg: {t.table_header_bg};
    --tbl-hdr-text: {t.table_header_text};
    --tbl-row-even: {t.table_row_even};
    --tbl-row-odd: {t.table_row_odd};
    --status-green: {t.status_green};
    --status-green-bg: {t.status_green_bg};
    --status-amber: {t.status_amber};
    --status-amber-bg: {t.status_amber_bg};
    --status-red: {t.status_red};
    --status-red-bg: {t.status_red_bg};
}}

.stApp {{
    background-color: var(--bg-primary);
    color: var(--text-primary);
    font-family: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
}}

.block-container,
[data-testid="stMainBlockContainer"] {{
    padding-top: 2.85rem !important;
    padding-bottom: 2rem !important;
    max-width: 1520px;
}}

/* Clean transparent header bar without Deploy/menu clutter */
header[data-testid="stHeader"] {{
    background: transparent !important;
    height: 2.25rem !important;
}}
[data-testid="stAppDeployButton"],
[data-testid="stMainMenu"],
[data-testid="stStatusWidget"],
.stDeployButton,
#MainMenu {{
    display: none !important;
}}

/* Sidebar Styling */
section[data-testid="stSidebar"] {{
    background-color: var(--sidebar-bg) !important;
    border-right: 1px solid var(--sidebar-border);
}}
section[data-testid="stSidebar"] * {{
    color: var(--sidebar-text);
}}
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stCaption {{
    color: var(--sidebar-muted) !important;
    font-size: 0.80rem;
    font-weight: 600;
    letter-spacing: 0.02em;
}}
section[data-testid="stSidebar"] .stButton button,
section[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] {{
    background-color: var(--accent-gold) !important;
    border: 1px solid var(--accent-gold) !important;
    color: #172B4D !important;
    font-weight: 700 !important;
    font-size: 0.78rem !important;
}}
section[data-testid="stSidebar"] .stButton button *,
section[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] * {{
    color: #172B4D !important;
}}
section[data-testid="stSidebar"] [data-baseweb="select"] > div,
section[data-testid="stSidebar"] [data-baseweb="input"] > div {{
    background-color: rgba(255, 255, 255, 0.08) !important;
    border-color: var(--sidebar-border) !important;
}}
section[data-testid="stSidebar"] [data-baseweb="tag"] {{
    background-color: var(--accent-gold) !important;
    color: #172B4D !important;
    font-weight: 600;
}}
section[data-testid="stSidebar"] [data-baseweb="tag"] span {{
    color: #172B4D !important;
}}

/* Headings */
h1, h2, h3, h4 {{
    color: var(--text-primary) !important;
    font-weight: 700 !important;
    letter-spacing: -0.015em;
}}

/* Terminal Header Banner */
.apex-header {{
    background-color: var(--bg-card);
    border: 1px solid var(--border-color);
    border-left: 4px solid var(--accent-gold);
    border-radius: 6px;
    padding: 0.9rem 1.25rem;
    margin-bottom: 0.9rem;
    box-shadow: var(--shadow-card);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.75rem;
}}
.apex-brand {{
    font-size: 1.28rem;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.2;
}}
.apex-sub {{
    font-size: 0.80rem;
    color: var(--text-secondary);
    margin-top: 0.2rem;
}}
.apex-badge {{
    display: inline-block;
    padding: 0.22rem 0.6rem;
    border-radius: 4px;
    font-size: 0.74rem;
    font-weight: 600;
    background-color: var(--accent-gold-bg);
    color: var(--accent-gold);
    border: 1px solid var(--accent-gold);
}}

/* Horizontal Navigation Bar */
div[data-testid="stHorizontalBlock"] .stButton button {{
    border-radius: 4px;
    font-weight: 600;
    font-size: 0.70rem !important;
    padding: 0.34rem 0.12rem !important;
    min-height: 36px !important;
    white-space: nowrap;
    transition: none;
}}
div[data-testid="stHorizontalBlock"] .stButton button p {{
    font-size: 0.70rem !important;
    margin: 0 !important;
}}
button[kind="primary"] {{
    background-color: var(--accent-primary) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--accent-primary) !important;
    border-bottom: 3px solid var(--accent-gold) !important;
}}
button[kind="secondary"] {{
    background-color: var(--bg-card) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-color) !important;
}}
button[kind="secondary"]:hover {{
    border-color: var(--accent-primary) !important;
    color: var(--accent-primary) !important;
}}

/* Native Streamlit Metric Cards */
div[data-testid="stMetric"] {{
    background-color: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 6px;
    padding: 0.65rem 0.85rem;
    min-height: 96px;
    box-shadow: var(--shadow-card);
}}
div[data-testid="stMetricLabel"] p {{
    color: var(--text-secondary) !important;
    font-size: 0.74rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
}}
div[data-testid="stMetricValue"] {{
    color: var(--text-primary) !important;
    font-size: 1.25rem !important;
    font-weight: 700 !important;
}}

/* KPI Cards */
.kpi-card {{
    background-color: var(--bg-card);
    border: 1px solid var(--border-color);
    border-top: 3px solid var(--accent-primary);
    border-radius: 6px;
    padding: 0.85rem 0.95rem;
    box-shadow: var(--shadow-card);
    min-height: 118px;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}}
.kpi-card.gold {{
    border-top-color: var(--accent-gold);
}}
.kpi-label {{
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--text-secondary);
    margin-bottom: 0.28rem;
}}
.kpi-value {{
    font-size: 1.42rem;
    font-weight: 700;
    color: var(--text-primary);
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
}}
.kpi-delta {{
    font-size: 0.75rem;
    font-weight: 600;
    margin-top: 0.32rem;
    display: inline-block;
    width: fit-content;
    padding: 0.12rem 0.42rem;
    border-radius: 3px;
}}
.kpi-delta.good {{ color: var(--status-green); background: var(--status-green-bg); }}
.kpi-delta.warn {{ color: var(--status-amber); background: var(--status-amber-bg); }}
.kpi-delta.bad {{ color: var(--status-red); background: var(--status-red-bg); }}
.kpi-delta.neutral {{ color: var(--text-secondary); background: var(--bg-card-alt); }}
.kpi-sub {{
    font-size: 0.71rem;
    color: var(--text-secondary);
    margin-top: 0.25rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}}

/* Section Panels */
.section-card {{
    background-color: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 6px;
    padding: 1rem 1.15rem;
    margin-bottom: 1rem;
    box-shadow: var(--shadow-card);
}}
.section-title {{
    font-size: 0.96rem;
    font-weight: 700;
    color: var(--text-primary);
    border-bottom: 1px solid var(--border-color);
    padding-bottom: 0.45rem;
    margin-bottom: 0.75rem;
}}

/* Institutional Financial Tables */
.fin-table-wrap {{
    overflow-x: auto;
    border: 1px solid var(--border-color);
    border-radius: 6px;
    background: var(--bg-card);
}}
.fin-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.78rem;
    font-variant-numeric: tabular-nums;
}}
.fin-table thead th {{
    background-color: var(--tbl-hdr-bg);
    color: var(--tbl-hdr-text);
    text-align: left;
    padding: 0.48rem 0.55rem;
    font-weight: 600;
    font-size: 0.71rem;
    letter-spacing: 0.025em;
    text-transform: uppercase;
    border-bottom: 2px solid var(--accent-gold);
    white-space: normal;
    line-height: 1.2;
}}
.fin-table tbody td {{
    padding: 0.42rem 0.55rem;
    border-bottom: 1px solid var(--border-color);
    color: var(--text-primary);
}}
.fin-table tbody tr:nth-child(even) {{
    background-color: var(--tbl-row-even);
}}
.fin-table tbody tr:nth-child(odd) {{
    background-color: var(--tbl-row-odd);
}}
.fin-table tbody tr:hover {{
    background-color: var(--accent-light);
}}
.num-col {{
    text-align: right !important;
}}

/* AI Insights Panel */
.ai-panel {{
    background-color: var(--bg-card);
    border: 1px solid var(--border-color);
    border-left: 4px solid var(--accent-primary);
    border-radius: 6px;
    padding: 1rem 1.2rem;
    margin-top: 0.75rem;
    box-shadow: var(--shadow-card);
}}
.ai-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.75rem;
    margin-top: 0.65rem;
}}
@media (max-width: 900px) {{
    .ai-grid {{ grid-template-columns: 1fr; }}
}}
.ai-box {{
    background-color: var(--bg-card-alt);
    border: 1px solid var(--border-color);
    border-radius: 5px;
    padding: 0.7rem 0.85rem;
}}
.ai-box-title {{
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--accent-primary);
    margin-bottom: 0.35rem;
}}
.ai-box-title.gold {{ color: var(--accent-gold); }}
.ai-box-title.green {{ color: var(--status-green); }}
.ai-box-title.amber {{ color: var(--status-amber); }}
.ai-box-title.red {{ color: var(--status-red); }}
.ai-box-body {{
    font-size: 0.83rem;
    color: var(--text-primary);
    line-height: 1.48;
}}

/* Status Pills */
.pill {{
    display: inline-block;
    padding: 0.14rem 0.48rem;
    border-radius: 3px;
    font-size: 0.72rem;
    font-weight: 600;
}}
.pill-green {{ color: var(--status-green); background: var(--status-green-bg); }}
.pill-amber {{ color: var(--status-amber); background: var(--status-amber-bg); }}
.pill-red {{ color: var(--status-red); background: var(--status-red-bg); }}
.pill-blue {{ color: var(--accent-primary); background: var(--accent-light); }}
</style>
"""


def style_plotly_figure(fig: go.Figure, t: ThemeTokens, title: str = "", height: int = 360) -> go.Figure:
    """Apply consistent institutional financial terminal styling to any Plotly chart."""
    fig.update_layout(
        template=t.plotly_template,
        title=dict(
            text=title,
            font=dict(size=13.5, color=t.text_primary, family="Inter, Segoe UI, sans-serif"),
            x=0.01,
            y=0.96,
            yanchor="top",
        ),
        paper_bgcolor=t.bg_card,
        plot_bgcolor=t.bg_card,
        font=dict(color=t.text_primary, size=11, family="Inter, Segoe UI, sans-serif"),
        height=height,
        margin=dict(l=44, r=22, t=72 if title else 28, b=36),
        colorway=list(t.chart_palette),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0.0,
            font=dict(size=10, color=t.text_secondary),
            bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(bgcolor=t.sidebar_bg, font_color=t.sidebar_text, font_size=11),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=t.border_color,
        tickfont=dict(color=t.text_secondary, size=10),
        title_font=dict(color=t.text_secondary, size=11),
    )
    fig.update_yaxes(
        gridcolor=t.chart_grid,
        zerolinecolor=t.border_color,
        tickfont=dict(color=t.text_secondary, size=10),
        title_font=dict(color=t.text_secondary, size=11),
    )
    return fig
