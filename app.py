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
DEEP_SKY = "#46869B"
SKY = "#6AA9BF"
PALE_SKY = "#87C9E0"
STONE = "#898478"
INK = "#1F1E0E"

TIER_COLORS = {
    "Top": TERRACOTTA,
    "Promising": DEEP_SKY,
    "Emerging": PALE_SKY,
}
TIER_ORDER = ["Top", "Promising", "Emerging"]


def style_fig(fig, height):
    fig.update_layout(
        height=height,
        font=dict(color=INK),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=20, l=10, r=10, b=10),
    )
    fig.update_xaxes(gridcolor="rgba(137,132,120,0.25)", linecolor=STONE)
    fig.update_yaxes(gridcolor="rgba(137,132,120,0.25)", linecolor=STONE)
    return fig


# Friendly column names for tables and export
DISPLAY_NAMES = {
    "risk_id": "Opportunity ID",
    "risk_category": "Category",
    "risk_description": "Description",
    "owner": "Opportunity Lead",
    "impact_level": "Impact",
    "probability_level": "Readiness",
    "priority_level": "Priority",
    "risk_score": "Opportunity Score",
    "risk_level": "Tier",
}

# ---------- Load data ----------
@st.cache_data
def load_data():
    df = pd.read_csv("data/synthetic_risk_register.csv")

    numeric_cols = ["impact_level", "probability_level", "priority_level"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "owner" not in df.columns:
        default_owners = [
            "IT", "Finance", "Operations", "Strategy", "Facilities",
            "HR", "Safety", "Compliance", "Security", "Communications"
        ]
        df["owner"] = (default_owners * ((len(df) // len(default_owners)) + 1))[:len(df)]

    # Opportunity score = impact x readiness
    df["risk_score"] = df["impact_level"] * df["probability_level"]

    def classify(score):
        if score >= 15:
            return "Top"
        elif score >= 8:
            return "Promising"
        return "Emerging"

    df["risk_level"] = df["risk_score"].apply(classify)
    return df

df = load_data()

# ---------- Sidebar ----------
st.sidebar.title("Opportunity Board")
st.sidebar.caption("Interactive community opportunity dashboard")

selected_categories = st.sidebar.multiselect(
    "Category",
    options=sorted(df["risk_category"].dropna().unique()),
    default=sorted(df["risk_category"].dropna().unique())
)

selected_levels = st.sidebar.multiselect(
    "Tier",
    options=TIER_ORDER,
    default=TIER_ORDER
)

selected_owners = st.sidebar.multiselect(
    "Opportunity Lead",
    options=sorted(df["owner"].dropna().unique()),
    default=sorted(df["owner"].dropna().unique())
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "[View code on GitHub](https://github.com/amandapacchacommunity/community-risk-intelligence-dashboard)"
)
st.sidebar.caption("All data is simulated for demonstration purposes.")

filtered_df = df[
    (df["risk_category"].isin(selected_categories)) &
    (df["risk_level"].isin(selected_levels)) &
    (df["owner"].isin(selected_owners))
].copy()

# ---------- Header ----------
st.title("Community Opportunity Intelligence Board")
st.markdown(
    "Simulated community data turned into planning signals: where to invest, "
    "partner, and act next, scored by impact and readiness."
)

# ---------- KPIs ----------
total = len(filtered_df)
top_count = len(filtered_df[filtered_df["risk_level"] == "Top"])
promising_count = len(filtered_df[filtered_df["risk_level"] == "Promising"])
avg_score = round(filtered_df["risk_score"].mean(), 1) if total > 0 else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Active Opportunities", total)
c2.metric("Top Opportunities", top_count)
c3.metric("Promising", promising_count)
c4.metric("Avg Opportunity Score", avg_score)

st.markdown("---")

# ---------- Row 1 ----------
left, right = st.columns([1, 1])

with left:
    st.subheader("Opportunities by Category")
    if not filtered_df.empty:
        category_counts = (
            filtered_df.groupby("risk_category")["risk_id"]
            .count()
            .reset_index(name="count")
            .sort_values("count", ascending=False)
        )

        fig_bar = px.bar(
            category_counts,
            x="risk_category",
            y="count",
            text="count",
            color_discrete_sequence=[DEEP_SKY],
        )
        fig_bar.update_layout(
            xaxis_title="Category",
            yaxis_title="Number of Opportunities",
            showlegend=False,
        )
        st.plotly_chart(style_fig(fig_bar, 420), use_container_width=True, theme=None)
    else:
        st.warning("No category data available.")

with right:
    st.subheader("Opportunity Tier Mix")
    if not filtered_df.empty:
        tier_mix = filtered_df["risk_level"].value_counts().reset_index()
        tier_mix.columns = ["tier", "count"]

        fig_pie = px.pie(
            tier_mix,
            names="tier",
            values="count",
            hole=0.55,
            color="tier",
            color_discrete_map=TIER_COLORS,
            category_orders={"tier": TIER_ORDER},
        )
        fig_pie.update_traces(marker=dict(line=dict(color="#F2EDE4", width=2)))
        st.plotly_chart(style_fig(fig_pie, 420), use_container_width=True, theme=None)
    else:
        st.warning("No tier data available.")

# ---------- Row 2 ----------
left2, right2 = st.columns([1.2, 1])

with left2:
    st.subheader("5x5 Opportunity Matrix")
    st.caption("Impact × readiness. Top-right cells are high-impact opportunities ready to move now.")

    matrix_df = pd.DataFrame(
        [(p, i) for p in range(1, 6) for i in range(1, 6)],
        columns=["probability_level", "impact_level"]
    )

    counts = (
        filtered_df.groupby(["probability_level", "impact_level"])
        .size()
        .reset_index(name="count")
    )

    matrix_df = matrix_df.merge(
        counts,
        on=["probability_level", "impact_level"],
        how="left"
    ).fillna({"count": 0})

    # Continuous score (1-25) so the blues deepen gradually toward the top-right
    z_values = []
    text_values = []
    for readiness in range(5, 0, -1):
        row_z = []
        row_text = []
        for impact in range(1, 6):
            match = matrix_df[
                (matrix_df["probability_level"] == readiness) &
                (matrix_df["impact_level"] == impact)
            ].iloc[0]
            row_z.append(readiness * impact)
            row_text.append(str(int(match["count"])))
        z_values.append(row_z)
        text_values.append(row_text)

    fig_matrix = go.Figure(
        data=go.Heatmap(
            z=z_values,
            text=text_values,
            texttemplate="%{text}",
            textfont={"size": 18},
            x=[1, 2, 3, 4, 5],
            y=[5, 4, 3, 2, 1],
            colorscale=[
                # Emerging (1-7): lightest blues; Promising (8-14): deepening blues;
                # Top (15-25): terracotta. Score s maps to (s - 1) / 24.
                [0.0, "#E3F1F6"],
                [0.25, PALE_SKY],
                [0.40, SKY],
                [0.57, DEEP_SKY],
                [0.575, TERRACOTTA],
                [1.0, "#8F3F2B"],
            ],
            zmin=1,
            zmax=25,
            xgap=3,
            ygap=3,
            showscale=False,
            hovertemplate="Impact: %{x}<br>Readiness: %{y}<br>Opportunities: %{text}<extra></extra>"
        )
    )

    fig_matrix.update_layout(
        xaxis_title="Impact",
        yaxis_title="Readiness",
    )
    style_fig(fig_matrix, 520)
    fig_matrix.update_xaxes(showgrid=False)
    fig_matrix.update_yaxes(showgrid=False)

    st.plotly_chart(fig_matrix, use_container_width=True, theme=None)

with right2:
    st.subheader("Top Opportunities")
    if not filtered_df.empty:
        top = (
            filtered_df.sort_values(
                ["risk_score", "impact_level", "probability_level"],
                ascending=[False, False, False]
            )[["risk_id", "risk_category", "owner", "risk_score", "risk_level"]]
            .head(7)
            .rename(columns=DISPLAY_NAMES)
        )
        st.dataframe(top, use_container_width=True, hide_index=True)
    else:
        st.warning("No top opportunities available.")

# ---------- Row 3 ----------
st.subheader("Opportunity Score by Lead")
if not filtered_df.empty:
    owner_scores = (
        filtered_df.groupby("owner", as_index=False)["risk_score"]
        .mean()
        .round(1)
        .sort_values("risk_score", ascending=False)
    )

    fig_owner = px.bar(
        owner_scores,
        x="owner",
        y="risk_score",
        text="risk_score",
        color_discrete_sequence=[SKY],
    )
    fig_owner.update_layout(
        xaxis_title="Opportunity Lead",
        yaxis_title="Average Opportunity Score",
    )
    st.plotly_chart(style_fig(fig_owner, 420), use_container_width=True, theme=None)
else:
    st.warning("No lead score data available.")

# ---------- Detailed table ----------
st.subheader("Opportunity Register")

display_cols = [
    "risk_id",
    "risk_category",
    "risk_description",
    "owner",
    "impact_level",
    "probability_level",
    "risk_score",
    "risk_level"
]
existing_cols = [col for col in display_cols if col in filtered_df.columns]

if not filtered_df.empty:
    st.dataframe(
        filtered_df[existing_cols]
        .sort_values("risk_score", ascending=False)
        .rename(columns=DISPLAY_NAMES),
        use_container_width=True,
        hide_index=True
    )
else:
    st.warning("No opportunities available for the selected filters.")

# ---------- Download ----------
st.subheader("Export")
csv = filtered_df.rename(columns=DISPLAY_NAMES).to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download filtered opportunity register (CSV)",
    data=csv,
    file_name="opportunity_register.csv",
    mime="text/csv"
)
