import math

import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(
    page_title="Community Opportunity Intelligence Board",
    page_icon="🌱",
    layout="wide"
)

# ---------- Palette ----------
TERRACOTTA = "#A74D36"
DEEP_BLUE = "#0B6E99"
OLIVE = "#7F8A2E"
LIGHT_BLUE = "#A9CBDB"
STONE = "#898478"
INK = "#1F1E0E"
SURFACE = "#F2EDE4"

# Tier colors (validated for color-vision deficiency against the app background;
# every chart also labels tiers by name or marker shape so color is never the only cue)
TIER_ORDER = ["Top", "Promising", "Emerging"]
TIER_COLORS = {"Top": TERRACOTTA, "Promising": DEEP_BLUE, "Emerging": OLIVE}
TIER_SYMBOLS = {"Top": "circle", "Promising": "diamond", "Emerging": "square"}
TIER_ICONS = {"Top": "🟥", "Promising": "🟦", "Emerging": "🟩"}

STATUS_ORDER = ["Idea", "Planning", "Ready", "Underway"]
PRIORITY_AREAS = {"Eastgate", "Southpoint", "Riverside"}


def style_fig(fig, height):
    fig.update_layout(
        height=height,
        font=dict(color=INK),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=30, l=60, r=20, b=50),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text="",
                    traceorder="normal"),
        hoverlabel=dict(bgcolor="white", font_color=INK),
    )
    fig.update_xaxes(gridcolor="rgba(137,132,120,0.2)", linecolor=STONE, zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor="rgba(137,132,120,0.2)", linecolor=STONE, zeroline=False, automargin=True)
    return fig


def money(x):
    if x >= 1_000_000:
        return f"${x / 1_000_000:.1f}M"
    if x >= 1_000:
        return f"${x / 1_000:.0f}K"
    return f"${x:,.0f}"


def show_chart(fig, height):
    st.plotly_chart(style_fig(fig, height), use_container_width=True, theme=None)


# Friendly column names for tables and export
DISPLAY_NAMES = {
    "opportunity_id": "ID",
    "title": "Opportunity",
    "category": "Category",
    "neighborhood": "Neighborhood",
    "lead": "Lead",
    "impact": "Impact",
    "readiness": "Readiness",
    "score": "Opportunity Score",
    "tier": "Tier",
    "status": "Stage",
    "residents_reached": "Residents Reached",
    "est_cost_usd": "Estimated Cost ($)",
    "funding_secured_usd": "Funding Secured ($)",
    "funding_gap_usd": "Funding Gap ($)",
    "pct_funded": "% Funded",
    "cost_per_resident": "Cost per Resident ($)",
    "months_to_launch": "Months to Launch",
    "partners": "Partners",
    "why_opportunity": "Why it's an opportunity",
    "next_step": "Next step",
    "description": "Description",
}


# ---------- Load data ----------
@st.cache_data
def load_data():
    df = pd.read_csv("data/community_opportunity_register.csv")
    num_cols = ["impact", "readiness", "residents_reached", "est_cost_usd",
                "funding_secured_usd", "months_to_launch", "partners"]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["score"] = df["impact"] * df["readiness"]
    df["tier"] = pd.cut(df["score"], bins=[0, 7, 14, 25], labels=["Emerging", "Promising", "Top"]).astype(str)
    df["funding_gap_usd"] = (df["est_cost_usd"] - df["funding_secured_usd"]).clip(lower=0)
    df["pct_funded"] = (df["funding_secured_usd"] / df["est_cost_usd"] * 100).round(0)
    df["cost_per_resident"] = (df["est_cost_usd"] / df["residents_reached"]).round(0)
    df["priority_area"] = df["neighborhood"].isin(PRIORITY_AREAS)
    return df


df = load_data()

# ---------- Sidebar ----------
st.sidebar.title("Opportunity Board")
st.sidebar.caption("Interactive community opportunity dashboard")


def multi(label, values, order=None):
    opts = [v for v in order if v in set(values)] if order else sorted(values.dropna().unique())
    return st.sidebar.multiselect(label, options=opts, default=opts)


sel_cat = multi("Category", df["category"])
sel_tier = multi("Tier", df["tier"], TIER_ORDER)
sel_status = multi("Stage", df["status"], STATUS_ORDER)
sel_hood = multi("Neighborhood", df["neighborhood"])
sel_lead = multi("Lead", df["lead"])
priority_only = st.sidebar.toggle(
    "Equity priority neighborhoods only", value=False,
    help="Eastgate, Southpoint, and Riverside: the neighborhoods with the greatest unmet need in this simulated city."
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "[View code on GitHub](https://github.com/amandapacchacommunity/community-risk-intelligence-dashboard)"
)
st.sidebar.caption("All data is simulated for demonstration purposes.")

f = df[
    df["category"].isin(sel_cat)
    & df["tier"].isin(sel_tier)
    & df["status"].isin(sel_status)
    & df["neighborhood"].isin(sel_hood)
    & df["lead"].isin(sel_lead)
].copy()
if priority_only:
    f = f[f["priority_area"]]

# ---------- Header ----------
# "by Amanda Paccha" badge: ties this app to the rest of the portfolio.
AP_BADGE = (
    '<style>.ap-badge{display:inline-flex;align-items:center;gap:8px;padding:4px 12px 4px 4px;'
    'background:#FFFDF8;color:#17211B !important;border:1px solid rgba(23,33,27,.18);border-radius:999px;'
    'font-size:12px;font-weight:600;line-height:1.2;text-decoration:none !important;margin:0 0 .5rem}'
    '.ap-badge:hover,.ap-badge:focus-visible{text-decoration:underline !important;text-underline-offset:3px}'
    '.ap-badge svg{display:block;width:22px;height:22px;flex:none}</style>'
    '<a class="ap-badge" href="https://amandapacchacommunity.github.io/resume2026/portfolio.html" target="_blank" rel="noopener" '
    'aria-label="By Amanda Paccha. See more of my work in the portfolio.">'
    '<svg viewBox="0 0 64 64" role="img" aria-label="Amanda Paccha logo" focusable="false">'
    '<circle cx="32" cy="32" r="32" fill="#17211B"/>'
    '<path fill="#D9EF65" d="M16.01 40.96 22.57 23.04H26.48L33.01 40.96H29.35L24.51 26.98L19.65 40.96ZM18.91 36.89 19.83 34.2H28.94L29.84 36.89ZM34.85 40.96V23.04H41.56Q43.74 23.04 45.17 23.78Q46.6 24.52 47.3 25.78Q47.99 27.03 47.99 28.65Q47.99 30.13 47.32 31.39Q46.66 32.64 45.22 33.42Q43.79 34.2 41.56 34.2H38.31V40.96ZM38.31 31.41H41.36Q43.02 31.41 43.75 30.66Q44.48 29.9 44.48 28.65Q44.48 27.32 43.75 26.59Q43.02 25.86 41.36 25.86H38.31Z"/></svg>'
    '<span>by Amanda Paccha</span></a>'
)
st.markdown(AP_BADGE, unsafe_allow_html=True)
st.title("Community Opportunity Intelligence Board")
st.markdown(
    "Simulated community data turned into planning signals: where to invest, "
    "partner, and act next, scored by impact and readiness."
)

if f.empty:
    st.warning("No opportunities match the current filters. Widen the filters in the sidebar.")
    st.stop()

# ---------- KPIs ----------
total = len(f)
top_count = int((f["tier"] == "Top").sum())
promising_count = int((f["tier"] == "Promising").sum())
avg_score = round(f["score"].mean(), 1)
residents = int(f["residents_reached"].sum())
cost = f["est_cost_usd"].sum()
secured = f["funding_secured_usd"].sum()
gap = f["funding_gap_usd"].sum()
pct_funded = round(secured / cost * 100) if cost else 0
priority_share = round(f["priority_area"].mean() * 100)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Active Opportunities", total,
          help="How many opportunities match the filters in the sidebar.")
c2.metric("Top Opportunities", top_count,
          help="Score 15–25: high impact and ready to act. Candidates to fund or launch now.")
c3.metric("Promising", promising_count,
          help="Score 8–14: worth developing. Usually needs partners, planning, or funding to get ready.")
c4.metric("Avg Opportunity Score", avg_score,
          help="Average of impact × readiness across the filtered list, on a 1–25 scale.")

c5, c6, c7, c8 = st.columns(4)
c5.metric("Residents Reached", f"{residents:,}",
          help="Estimated people who would benefit if every filtered opportunity went ahead. Some people may be counted in more than one.")
c6.metric("Total Investment", money(cost),
          help="Estimated combined cost of the filtered opportunities.")
c7.metric("Funding Gap", money(gap), delta=f"{pct_funded}% funded", delta_color="off",
          help="Money still needed: estimated cost minus funding already secured.")
c8.metric("In Priority Neighborhoods", f"{priority_share}%",
          help="Share of opportunities located in Eastgate, Southpoint, or Riverside.")

if avg_score >= 15:
    band = "the **Top** range (15–25): the portfolio is mostly high-impact and ready to move"
elif avg_score >= 8:
    band = "the **Promising** range (8–14): solid potential, with some work needed before launch"
else:
    band = "the **Emerging** range (1–7): early ideas that need more groundwork"
st.caption(
    f"Reading the numbers: an average score of {avg_score} sits in {band}. "
    f"{round(top_count / total * 100)}% of the filtered opportunities are Top tier, "
    f"and {pct_funded}% of the needed money is already secured."
)

with st.expander("How to read this dashboard", expanded=False):
    st.markdown(
        """
**What this is.** A simulated register of 30 community opportunities in a fictional city. Each one is rated on two 1–5 scales:

- **Impact**: how much difference it would make for the community (1 = small, 5 = transformational).
- **Readiness**: how prepared we are to act (1 = idea stage, 5 = partners, funding, and plan in place).

**Opportunity Score = Impact × Readiness**, so scores run from 1 to 25.

| Tier | Score | What it means | Typical next step |
|---|---|---|---|
| 🟥 **Top** | 15–25 | High impact and ready to go | Fund, launch, or scale now |
| 🟦 **Promising** | 8–14 | Real potential, not fully ready | Build partnerships, secure funding, plan |
| 🟩 **Emerging** | 1–7 | Early-stage or limited reach | Watch, research, revisit next cycle |

Each opportunity also has an estimated **cost**, **funding secured**, **residents reached**, **months to launch**,
a **stage** (Idea → Planning → Ready → Underway), and a **neighborhood**. Eastgate, Southpoint, and Riverside
are **equity priority neighborhoods** with the greatest unmet need.

**How to read the 5×5 matrix.** Each cell counts how many opportunities share that impact and readiness rating.
Move **right** for more impact and **up** for more readiness. The top-right cells are the strongest candidates.
A big number just below them means a group that is close to Top tier and may only need a readiness boost
(a partner, a grant, a pilot). Hover over a cell to see which opportunities are in it.

**Example.** An opportunity rated Impact 5 and Readiness 3 scores 15, so it is Top tier.
The same idea at Readiness 2 scores 10 and falls back to Promising until it is better prepared.

**Using the filters.** Narrow by category, tier, stage, neighborhood, or lead in the sidebar. Every chart,
number, and the CSV export update to match.
"""
    )


def opportunity_card(row):
    with st.container(border=True):
        st.caption(f"{row['opportunity_id']} · {row['category']} · {row['neighborhood']} · Lead: {row['lead']}")
        st.markdown(f"#### {row['title']}")
        st.markdown(
            f"{TIER_ICONS.get(row['tier'], '')} **{row['tier']}** · "
            f"Score **{int(row['score'])}**/25 · Impact {int(row['impact'])} · "
            f"Readiness {int(row['readiness'])} · Stage: {row['status']}"
        )
        st.markdown(f"**Why it's an opportunity:** {row['why_opportunity']}")
        st.markdown(f"**Next step:** {row['next_step']}")
        st.caption(
            f"Reaches ~{int(row['residents_reached']):,} residents · Cost {money(row['est_cost_usd'])} "
            f"({int(row['pct_funded'])}% funded) · About {int(row['months_to_launch'])} months to launch"
        )


# ---------- Spotlight ----------
st.markdown("---")
st.subheader("Opportunity Spotlight")
spotlight = f[f["tier"] == "Top"].sort_values(["score", "impact", "residents_reached"], ascending=False)
if spotlight.empty:
    st.info("No Top-tier opportunities match the current filters.")
else:
    shown = spotlight.head(4)
    st.caption(
        f"The highest-scoring Top-tier opportunities (score 15+): high impact and ready to act on now. "
        f"Showing {len(shown)} of {len(spotlight)}; use Explore below to see the rest."
    )
    cols = st.columns(2)
    for i, (_, row) in enumerate(shown.iterrows()):
        with cols[i % 2]:
            opportunity_card(row)

# ---------- Explore any opportunity ----------
st.subheader("Explore an Opportunity")
ordered = f.sort_values("score", ascending=False)
labels = {f"{r['title']} ({r['tier']}, score {int(r['score'])})": idx for idx, r in ordered.iterrows()}
choice = st.selectbox("Pick an opportunity to see why it matters and what comes next", list(labels))
opportunity_card(f.loc[labels[choice]])

st.markdown("---")

# ---------- Where to act: quick wins + matrix ----------
st.header("Where to Act")

left, right = st.columns([1.2, 1])

with left:
    st.subheader("Quick Wins: Score vs. Cost per Resident")
    st.caption(
        "Each point is one opportunity. **Up** = higher score; **left** = cheaper per person reached "
        "(log scale). The top-left box holds quick wins: strong, ready, and low-cost per resident. "
        "Top-right ideas are strong but expensive, so they need bigger funding plans."
    )
    median_cpr = f["cost_per_resident"].median()
    fig_q = go.Figure()
    x_lo, x_hi = f["cost_per_resident"].min() / 1.6, f["cost_per_resident"].max() * 1.6
    # Shaded quick-win zone and guide lines drawn as traces so they sit correctly on the log axis
    fig_q.add_trace(go.Scatter(
        x=[x_lo, median_cpr, median_cpr, x_lo, x_lo], y=[14.5, 14.5, 25.9, 25.9, 14.5],
        mode="lines", fill="toself", fillcolor="rgba(167,77,54,0.08)", line=dict(width=0),
        hoverinfo="skip", showlegend=False,
    ))
    fig_q.add_trace(go.Scatter(x=[median_cpr, median_cpr], y=[0, 26], mode="lines",
                               line=dict(color=STONE, dash="dot", width=1), hoverinfo="skip", showlegend=False))
    fig_q.add_trace(go.Scatter(x=[x_lo, x_hi], y=[14.5, 14.5], mode="lines",
                               line=dict(color=STONE, dash="dot", width=1), hoverinfo="skip", showlegend=False))
    fig_q.add_annotation(x=0, y=25.5, xref="paper", yref="y", text="Quick wins", showarrow=False,
                         xanchor="left", font=dict(color=TERRACOTTA, size=13))
    for tier in TIER_ORDER:
        d = f[f["tier"] == tier]
        if d.empty:
            continue
        fig_q.add_trace(go.Scatter(
            x=d["cost_per_resident"], y=d["score"], mode="markers", name=tier,
            marker=dict(size=13, color=TIER_COLORS[tier], symbol=TIER_SYMBOLS[tier],
                        line=dict(color=SURFACE, width=2)),
            customdata=d[["title", "residents_reached", "est_cost_usd"]].values,
            hovertemplate="<b>%{customdata[0]}</b><br>Score %{y}<br>$%{x:,.0f} per resident"
                          "<br>Reaches %{customdata[1]:,} residents<extra></extra>",
        ))
    fig_q.update_xaxes(type="log", title="Cost per resident reached ($, log scale)", tickprefix="$",
                       range=[math.log10(x_lo), math.log10(x_hi)])
    fig_q.update_yaxes(title="Opportunity score", range=[0, 26])
    show_chart(fig_q, 460)

with right:
    st.subheader("5×5 Opportunity Matrix")
    st.caption(
        "Numbers are counts of opportunities. Right = more impact, up = more readiness. "
        "Color shows the tier of each cell. Hover to see which opportunities are in it."
    )
    z, text, hover = [], [], []
    for readiness in range(5, 0, -1):
        rz, rt, rh = [], [], []
        for impact in range(1, 6):
            cell = f[(f["readiness"] == readiness) & (f["impact"] == impact)]
            rz.append(readiness * impact)
            rt.append(str(len(cell)))
            rh.append("<br>".join("• " + t for t in cell["title"]) if len(cell) else "None")
        z.append(rz)
        text.append(rt)
        hover.append(rh)
    # Score s maps to (s - 1) / 24: Emerging 1–7 olive, Promising 8–14 blue, Top 15–25 terracotta
    fig_m = go.Figure(go.Heatmap(
        z=z, text=text, texttemplate="%{text}", textfont={"size": 17},
        x=[1, 2, 3, 4, 5], y=[5, 4, 3, 2, 1],
        colorscale=[
            [0.0, "#E4E6CC"], [0.27, "#B9C07A"],
            [0.28, "#C9DEE8"], [0.56, "#3F8DB2"],
            [0.57, "#D9A897"], [1.0, "#8F3F2B"],
        ],
        zmin=1, zmax=25, xgap=3, ygap=3, showscale=False,
        customdata=hover,
        hovertemplate="Impact %{x} × Readiness %{y}<br>%{customdata}<extra></extra>",
    ))
    fig_m.update_xaxes(title="Impact", showgrid=False, tickvals=[1, 2, 3, 4, 5])
    fig_m.update_yaxes(title="Readiness", showgrid=False, tickvals=[1, 2, 3, 4, 5])
    show_chart(fig_m, 460)

# ---------- Funding & pipeline ----------
st.header("Funding and Pipeline")
left2, right2 = st.columns(2)

with left2:
    st.subheader("Funding Gap by Category")
    st.caption(
        "Dark blue is money already secured; light blue is what is still needed. "
        "Long light bars show where fundraising or grant applications would unlock the most."
    )
    fund = (f.groupby("category", as_index=False)[["funding_secured_usd", "funding_gap_usd"]].sum()
            .assign(total=lambda d: d.funding_secured_usd + d.funding_gap_usd)
            .sort_values("total"))
    fig_f = go.Figure()
    fig_f.add_trace(go.Bar(
        y=fund["category"], x=fund["funding_secured_usd"] / 1e6, name="Secured", orientation="h",
        marker=dict(color=DEEP_BLUE, line=dict(color=SURFACE, width=2)),
        hovertemplate="%{y}<br>Secured: $%{x:.2f}M<extra></extra>",
    ))
    fig_f.add_trace(go.Bar(
        y=fund["category"], x=fund["funding_gap_usd"] / 1e6, name="Still needed", orientation="h",
        marker=dict(color=LIGHT_BLUE, line=dict(color=SURFACE, width=2)),
        text=[money(v) for v in fund["funding_gap_usd"]], textposition="outside",
        textfont=dict(color=INK, size=11), cliponaxis=False,
        hovertemplate="%{y}<br>Still needed: $%{x:.2f}M<extra></extra>",
    ))
    fig_f.update_layout(barmode="stack", bargap=0.35)
    fig_f.update_xaxes(title="Millions of dollars", tickprefix="$", ticksuffix="M",
                       range=[0, fund["total"].max() / 1e6 * 1.18])
    fig_f.update_yaxes(title="")
    show_chart(fig_f, 420)

with right2:
    st.subheader("Pipeline by Stage")
    st.caption(
        "How many opportunities sit at each stage, split by tier. A tall Idea or Planning bar with lots of "
        "Top or Promising work means strong ideas are waiting on resources to move forward."
    )
    pipe = (f.groupby(["status", "tier"]).size().reset_index(name="count"))
    fig_p = px.bar(
        pipe, x="status", y="count", color="tier",
        category_orders={"status": [s for s in STATUS_ORDER if s in set(f["status"])], "tier": TIER_ORDER},
        color_discrete_map=TIER_COLORS,
    )
    fig_p.update_traces(marker_line_color=SURFACE, marker_line_width=2,
                        hovertemplate="%{x}<br>%{fullData.name}: %{y}<extra></extra>")
    totals = f["status"].value_counts()
    for s, n in totals.items():
        fig_p.add_annotation(x=s, y=n, text=str(n), showarrow=False, yshift=10, font=dict(color=INK))
    fig_p.update_layout(bargap=0.4)
    fig_p.update_xaxes(title="Stage")
    fig_p.update_yaxes(title="Number of opportunities", dtick=2)
    show_chart(fig_p, 420)

# ---------- Equity & timing ----------
st.header("Equity and Timing")
left3, right3 = st.columns(2)

with left3:
    st.subheader("Equity Lens: Residents Reached by Neighborhood")
    st.caption(
        "Blue bars are equity priority neighborhoods; gray bars are other areas. "
        "If priority bars are short, the pipeline may not be reaching the people with the greatest need."
    )
    hood = (f.groupby(["neighborhood", "priority_area"], as_index=False)
            .agg(residents=("residents_reached", "sum"), n=("opportunity_id", "count"))
            .sort_values("residents"))
    fig_e = go.Figure(go.Bar(
        y=hood["neighborhood"], x=hood["residents"], orientation="h",
        marker=dict(color=[DEEP_BLUE if p else STONE for p in hood["priority_area"]],
                    line=dict(color=SURFACE, width=2)),
        text=[f"{r:,} · {'priority' if p else 'other'}" for r, p in zip(hood["residents"], hood["priority_area"])],
        textposition="outside", textfont=dict(color=INK, size=11), cliponaxis=False,
        customdata=hood["n"],
        hovertemplate="%{y}<br>%{x:,} residents<br>%{customdata} opportunities<extra></extra>",
    ))
    fig_e.update_layout(bargap=0.35)
    fig_e.update_xaxes(title="Estimated residents reached", range=[0, hood["residents"].max() * 1.45])
    fig_e.update_yaxes(title="")
    show_chart(fig_e, 420)

with right3:
    st.subheader("Launch Timeline: What Could Start Soonest")
    st.caption(
        "Months until each opportunity could launch, shortest at the top. "
        "Top-tier items near the top are the fastest way to show results."
    )
    tl = f.sort_values(["months_to_launch", "score"], ascending=[False, True]).tail(15)
    fig_t = go.Figure()
    for tier in TIER_ORDER:
        d = tl[tl["tier"] == tier]
        if d.empty:
            continue
        fig_t.add_trace(go.Bar(
            y=d["title"], x=d["months_to_launch"], orientation="h", name=tier,
            marker=dict(color=TIER_COLORS[tier], line=dict(color=SURFACE, width=2)),
            text=d["months_to_launch"], textposition="outside", textfont=dict(color=INK, size=11),
            cliponaxis=False,
            hovertemplate="%{y}<br>%{x} months to launch<extra>" + tier + "</extra>",
        ))
    fig_t.update_layout(barmode="overlay", bargap=0.3)
    fig_t.update_yaxes(title="", categoryorder="array", categoryarray=list(tl["title"]))
    fig_t.update_xaxes(title="Months to launch")
    st.caption(f"Showing the {len(tl)} opportunities that could launch soonest.")
    show_chart(fig_t, 460)

# ---------- Ranking + leads ----------
st.header("Rankings")
left4, right4 = st.columns([1, 1])

with left4:
    st.subheader("Ranked Opportunities")
    st.caption("The ten highest-scoring opportunities. Ties are broken by impact, then residents reached.")
    top = (f.sort_values(["score", "impact", "residents_reached"], ascending=False)
           [["title", "category", "neighborhood", "score", "tier"]].head(10)
           .rename(columns=DISPLAY_NAMES))
    st.dataframe(top, use_container_width=True, hide_index=True)

with right4:
    st.subheader("Opportunity Score by Lead")
    st.caption(
        "Average score of the opportunities each lead owns. Above 15 means a lead's work is mostly Top tier; "
        "below 8 suggests early-stage work that may need support."
    )
    lead_scores = (f.groupby("lead", as_index=False)["score"].mean().round(1).sort_values("score"))
    fig_l = go.Figure(go.Bar(
        y=lead_scores["lead"], x=lead_scores["score"], orientation="h",
        marker=dict(color=DEEP_BLUE, line=dict(color=SURFACE, width=2)),
        text=lead_scores["score"], textposition="outside", textfont=dict(color=INK, size=11), cliponaxis=False,
        hovertemplate="%{y}<br>Average score %{x}<extra></extra>",
    ))
    fig_l.add_vline(x=15, line=dict(color=TERRACOTTA, dash="dot", width=1))
    fig_l.add_annotation(x=15, y=1.02, yref="paper", text="Top tier", showarrow=False,
                         font=dict(color=TERRACOTTA, size=11), xanchor="left")
    fig_l.update_xaxes(title="Average opportunity score", range=[0, 26])
    fig_l.update_yaxes(title="")
    show_chart(fig_l, 420)

# ---------- Register ----------
st.subheader("Opportunity Register")
st.caption("The full list behind every chart, sorted by score. Click a column header to re-sort.")
register_cols = ["opportunity_id", "title", "category", "neighborhood", "lead", "status", "impact", "readiness",
                 "score", "tier", "residents_reached", "est_cost_usd", "funding_secured_usd", "pct_funded",
                 "months_to_launch", "why_opportunity", "next_step"]
st.dataframe(
    f[register_cols].sort_values("score", ascending=False).rename(columns=DISPLAY_NAMES),
    use_container_width=True, hide_index=True,
)

# ---------- Download ----------
st.subheader("Export")
export_cols = register_cols + ["funding_gap_usd", "cost_per_resident", "partners", "description"]
csv = f[export_cols].rename(columns=DISPLAY_NAMES).to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download filtered opportunity register (CSV)",
    data=csv,
    file_name="opportunity_register.csv",
    mime="text/csv"
)
