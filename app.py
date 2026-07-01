"""
==================================================
LIVING DIGITAL ARCHIVE
Student Activism in South Africa — #FeesMustFall
==================================================

Run with:
    streamlit run app.py

Requires data/protest_data.csv. If the file is missing,
run `python generate_data.py` first to create it.

Dependencies: see requirements.txt
"""

import os
import sys

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import networkx as nx
import matplotlib.pyplot as plt
from datetime import datetime

# ------------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------------
st.set_page_config(page_title="Living Digital Archive", layout="wide")

st.title("🎓 A Living Digital Archive of Student Activism in South Africa")
st.markdown(
    "A Digital Humanities platform preserving the voices, movements, and "
    "histories of **#FeesMustFall (2015–2021)**."
)

# ------------------------------------------------------------------
# PROVINCE CENTROIDS
# Used for the scatter_mapbox — Plotly's choropleth only supports
# country-level geocoding, so province names would render blank there.
# ------------------------------------------------------------------
PROVINCE_COORDS = {
    "Western Cape":   (-33.2278, 21.8569),
    "Gauteng":        (-26.2708, 28.1123),
    "KwaZulu-Natal":  (-28.5305, 30.8958),
    "Eastern Cape":   (-32.2968, 26.4194),
    "Free State":     (-28.4541, 26.7968),
    "Limpopo":        (-23.4013, 29.4179),
    "Mpumalanga":     (-25.5653, 30.5279),
    "North West":     (-25.8560, 25.6403),
    "Northern Cape":  (-29.0467, 21.8569),
}

# ------------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------------
DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "protest_data.csv")


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    """
    Load pre-generated CSV. Cached so it is only read once per session,
    not on every widget interaction.
    """
    df = pd.read_csv(path, parse_dates=["Date"])
    df["Year"] = df["Year"].astype(int)
    return df


if not os.path.exists(DATA_PATH):
    st.error(
        f"Data file not found: `{DATA_PATH}`\n\n"
        "Run `python generate_data.py` to create it, then refresh this page."
    )
    st.stop()

df = load_data(DATA_PATH)

# Fixed intensity ceiling — computed once from the FULL dataset so
# the gauge color zones stay meaningful as filters narrow.
MAX_INTENSITY = (
    df["Posts"].sum() * 0.3
    + df["Participants"].sum() * 0.3
    + df["Engagement"].sum() * 0.2
    + df["University"].nunique() * 1000
)

# ------------------------------------------------------------------
# SIDEBAR FILTERS
# ------------------------------------------------------------------
st.sidebar.header("🎛 Filters")

FILTER_DEFAULTS = {
    "f_province":   list(df["Province"].unique()),
    "f_university": list(df["University"].unique()),
    "f_year":       sorted(df["Year"].unique()),
    "f_issue":      list(df["Issue"].unique()),
    "f_sentiment":  list(df["Sentiment"].unique()),
}

for key, default in FILTER_DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = default

province   = st.sidebar.multiselect("Province",   df["Province"].unique(),          key="f_province")
university = st.sidebar.multiselect("University", df["University"].unique(),         key="f_university")
year       = st.sidebar.multiselect("Year",       sorted(df["Year"].unique()),       key="f_year")
issue      = st.sidebar.multiselect("Issue",      df["Issue"].unique(),              key="f_issue")
sentiment  = st.sidebar.multiselect("Sentiment",  df["Sentiment"].unique(),          key="f_sentiment")

if st.sidebar.button("🔄 Reset Filters"):
    for key, default in FILTER_DEFAULTS.items():
        st.session_state[key] = default
    st.rerun()

filtered = df[
    df["Province"].isin(province)
    & df["University"].isin(university)
    & df["Year"].isin(year)
    & df["Issue"].isin(issue)
    & df["Sentiment"].isin(sentiment)
]

# ------------------------------------------------------------------
# FOCUS MODE
# ------------------------------------------------------------------
st.info(
    f"📌 **Focus Mode** — "
    f"Records: {len(filtered)}  |  "
    f"Universities: {filtered['University'].nunique()}  |  "
    f"Provinces: {filtered['Province'].nunique()}"
)

if filtered.empty:
    st.warning(
        "No records match the current filters. "
        "Try widening your selection or hit 🔄 Reset Filters."
    )
    st.stop()

# ------------------------------------------------------------------
# KPIs
# ------------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)
col1.metric("Posts",        f"{filtered['Posts'].sum():,}")
col2.metric("Participants", f"{filtered['Participants'].sum():,}")
col3.metric("Engagement",   f"{filtered['Engagement'].sum():,}")
col4.metric("Universities", filtered["University"].nunique())

# ------------------------------------------------------------------
# TABS
# ------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📊 Dashboard",
    "🗣 Voices",
    "📅 Timeline",
    "🗺 Map",
    "📚 Media Hub",
    "📖 Story Mode",
    "⚖ Governance",
])

# ==================================================================
# TAB 1 — DASHBOARD
# ==================================================================
with tab1:

    st.header("Movement Trends")
    timeline = filtered.groupby("Date")["Posts"].sum().reset_index()
    st.plotly_chart(
        px.line(timeline, x="Date", y="Posts"),
        use_container_width=True,
    )

    st.header("Key Issues")
    issue_chart = filtered.groupby("Issue")["Posts"].sum().reset_index()
    st.plotly_chart(
        px.bar(issue_chart, x="Issue", y="Posts"),
        use_container_width=True,
    )

    # ---- Movement Intensity gauge ----
    st.header("Movement Intensity")
    intensity = (
        filtered["Posts"].sum() * 0.3
        + filtered["Participants"].sum() * 0.3
        + filtered["Engagement"].sum() * 0.2
        + filtered["University"].nunique() * 1000
    )
    gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=intensity,
        title={"text": "Movement Intensity (current selection vs. full archive)"},
        gauge={
            "axis": {"range": [0, MAX_INTENSITY]},
            "bar":  {"color": "#343a40"},
            "steps": [
                {"range": [0,                    MAX_INTENSITY * 0.4], "color": "#d4edda"},
                {"range": [MAX_INTENSITY * 0.4,  MAX_INTENSITY * 0.7], "color": "#fff3cd"},
                {"range": [MAX_INTENSITY * 0.7,  MAX_INTENSITY],       "color": "#f8d7da"},
            ],
        },
    ))
    st.plotly_chart(gauge, use_container_width=True)
    st.caption(
        "Scored against the full archive's totals — so this moves meaningfully "
        "as you narrow or widen the filter selection above."
    )

    # ---- Actor network ----
    st.header("🕸 Movement Network")
    G = nx.Graph()
    G.add_edges_from([
        ("Students", "SRC"),
        ("SRC", "University"),
        ("Students", "Government"),
        ("Activists", "Students"),
        ("Community", "Students"),
    ])
    pos = nx.spring_layout(G, seed=7)
    net_fig, net_ax = plt.subplots()
    nx.draw(G, pos, with_labels=True, node_color="lightblue", node_size=2000, ax=net_ax)
    st.pyplot(net_fig)
    st.caption("Illustrative actor relationships — not derived from the filtered data.")

    # ---- Protest heat ----
    st.header("🔥 Protest Heat Overview")
    heat = filtered.groupby("Year")["Posts"].sum()
    st.bar_chart(heat)

# ==================================================================
# TAB 2 — VOICES
# ==================================================================
with tab2:

    st.header("🗣 Voices From The Movement")
    st.markdown(f'> "{np.random.choice(filtered["Voice"])}"')
    st.dataframe(filtered[["University", "Voice", "Actor"]])

    # ---- Keyword search ----
    st.header("🔍 Search the Archive")
    query = st.text_input("Search keywords (e.g. NSFAS, fees, protest)")
    if query:
        results = filtered[
            filtered["Voice"].str.contains(query, case=False, regex=False, na=False)
            | filtered["Issue"].str.contains(query, case=False, regex=False, na=False)
        ]
        if results.empty:
            st.write(f'No matches for "{query}" in the current selection.')
        else:
            st.write(f'{len(results)} match(es) for "{query}":')
            st.dataframe(results)

    # ---- Memory Wall ----
    st.header("🧠 Digital Memory Wall")
    wall_n = min(5, len(filtered))
    for _, row in filtered.sample(n=wall_n, random_state=None).iterrows():
        st.markdown(f'> "{row["Voice"]}"\n— *{row["University"]}*\n\n---')

# ==================================================================
# TAB 3 — TIMELINE
# ==================================================================
with tab3:

    st.header("📅 Protest Timeline (Key Events 2015–2021)")
    events = [
        ("2015-10-14", "Nationwide #FeesMustFall protests begin"),
        ("2015-10-21", "Parliament march in Cape Town"),
        ("2015-11-04", "Government announces fee freeze"),
        ("2016-02-24", "Wits protests resume over registration"),
        ("2016-09-19", "Second wave of protests spreads nationally"),
        ("2017-03-10", "Continued protests over financial exclusion"),
        ("2018-08-15", "NSFAS reform discussions intensify"),
        ("2019-09-05", "Student funding protests continue"),
        ("2020-03-20", "COVID-19 disrupts campus protests"),
        ("2021-10-14", "Six-year reflection on movement impact"),
    ]
    for d, e in events:
        st.write(f"📌 {d} — {e}")

    st.header("📊 What Has Changed Since 2015?")
    comparison = pd.DataFrame({
        "Indicator": ["Student Participation", "Protest Activity", "Financial Exclusion Mentions"],
        "2015": [8000, 120, 300],
        "2021": [5000,  60, 200],
    })
    st.plotly_chart(
        px.bar(comparison, x="Indicator", y=["2015", "2021"], barmode="group"),
        use_container_width=True,
    )
    st.caption(
        "Illustrative figures — not measured data. Replace with real sources "
        "before making historical claims."
    )

# ==================================================================
# TAB 4 — MAP
# ==================================================================
with tab4:

    st.header("🗺 Provincial Activity Map")
    map_df = filtered.groupby("Province")["Posts"].sum().reset_index()
    map_df["lat"] = map_df["Province"].map(lambda p: PROVINCE_COORDS[p][0])
    map_df["lon"] = map_df["Province"].map(lambda p: PROVINCE_COORDS[p][1])

    fig = px.scatter_mapbox(
        map_df,
        lat="lat", lon="lon",
        size="Posts", color="Posts",
        color_continuous_scale="Reds",
        size_max=50, zoom=4.3,
        hover_name="Province",
        mapbox_style="carto-positron",
    )
    fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0})
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        "Only provinces with a university in this dataset appear "
        "(Western Cape, Gauteng, KwaZulu-Natal, Eastern Cape). "
        "The other 5 SA provinces have no records in this simulated archive."
    )

# ==================================================================
# TAB 5 — MEDIA HUB
# ==================================================================
with tab5:

    st.header("📚 Media Archive & Learning Hub")

    st.subheader("📖 Articles")
    st.markdown("""
**Title:** How #FeesMustFall Changed South African Higher Education
**Year:** 2016 | **Why it matters:** Policy impact and student mobilisation.

---

**Title:** Student Protests and Financial Exclusion in SA
**Year:** 2017 | **Why it matters:** Structural inequality in universities.
""")

    st.subheader("🎥 Videos")
    st.info("Add real archival video URLs here — replace this placeholder before presenting.")

# ==================================================================
# TAB 6 — STORY MODE
# ==================================================================
with tab6:

    st.header("📖 Tell Me The Story")
    st.markdown("""
### Chapter 1
Students raised concerns about rising tuition fees.

### Chapter 2
Universities across South Africa joined the movement.

### Chapter 3
Social media amplified student voices.

### Chapter 4
Government introduced fee freezes.

### Chapter 5
The movement became part of national history.
""")

# ==================================================================
# TAB 7 — GOVERNANCE
# ==================================================================
with tab7:

    st.header("⚖ Data Governance & Ethics")
    st.success("""
✔ Fictional + historical hybrid dataset
✔ No personal data used
✔ Designed for educational purposes
✔ Supports future multilingual expansion (isiZulu, isiXhosa, Sesotho)
✔ Transparent and reproducible
""")

    st.header("👥 Communities Served")
    st.markdown("""
- Researchers
- Journalists
- Activists
- General Public
""")

# ------------------------------------------------------------------
# FOOTER
# ------------------------------------------------------------------
st.markdown("---")
st.caption("AADHIH Hackathon Project | Digital Humanities Prototype")
