
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="U.S. Measles Dashboard",
    page_icon="🦠",
    layout="wide"
)

st.title("🦠 U.S. Measles Dashboard")
st.caption("County-level measles surveillance and population data")

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent
DATA_FILE = PROJECT_DIR / "data" / "us_county_measles_population.csv"

if not DATA_FILE.exists():
    st.error("County data file not found.")
    st.info("Run scripts/build_data.py first to download the data.")
    st.stop()

df = pd.read_csv(DATA_FILE, dtype={"FIPS": str})

required_columns = [
    "FIPS", "State", "County", "Population",
    "Measles_Cases", "Cases_Per_100k", "Data_Match"
]

missing = [c for c in required_columns if c not in df.columns]

if missing:
    st.error(f"Missing columns in data file: {missing}")
    st.stop()

df["FIPS"] = df["FIPS"].str.zfill(5)

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

states = ["All States"] + sorted(df["State"].dropna().unique().tolist())

selected_state = st.sidebar.selectbox(
    "Select State",
    states
)

metric = st.sidebar.radio(
    "Map Metric",
    ["Total Cases", "Cases per 100,000"]
)

if selected_state != "All States":
    filtered = df[df["State"] == selected_state].copy()
else:
    filtered = df.copy()

# Do not confuse unmatched records with verified zero cases.
matched = filtered[filtered["Data_Match"] == "Matched"].copy()

# --------------------------------------------------
# TOP METRICS
# --------------------------------------------------

total_cases = matched["Measles_Cases"].sum()
counties_with_cases = (matched["Measles_Cases"] > 0).sum()
population = matched["Population"].sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Reported County Cases", f"{total_cases:,.0f}")
col2.metric("Counties with Cases", f"{counties_with_cases:,}")
col3.metric("Counties Matched", f"{len(matched):,}")
col4.metric("Population Represented", f"{population:,.0f}")

st.divider()

# --------------------------------------------------
# COUNTY MAP
# --------------------------------------------------

st.subheader("Measles Cases by County")

if metric == "Total Cases":
    color_column = "Measles_Cases"
    color_label = "Reported Cases"
else:
    color_column = "Cases_Per_100k"
    color_label = "Cases per 100,000"

# Only counties with matched records are mapped.
map_data = matched.copy()

if map_data.empty:
    st.warning("No matched county records for this selection.")
else:
    fig = px.choropleth(
        map_data,
        geojson="https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json",
        locations="FIPS",
        color=color_column,
        color_continuous_scale="YlOrRd",
        featureidkey="id",
        scope="usa",
        hover_name="County",
        hover_data={
            "State": True,
            "Measles_Cases": ":,.0f",
            "Population": ":,.0f",
            "Cases_Per_100k": ":.2f",
            "FIPS": False
        },
        labels={
            "Measles_Cases": "Reported Cases",
            "Cases_Per_100k": "Cases per 100k"
        }
    )

    fig.update_layout(
        height=650,
        margin={"r": 0, "t": 10, "l": 0, "b": 0}
    )

    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# COUNTY RANKINGS
# --------------------------------------------------

st.subheader("County Rankings")

top_counties = matched.sort_values(
    "Measles_Cases",
    ascending=False
).head(25)

st.dataframe(
    top_counties[
        [
            "County",
            "State",
            "Measles_Cases",
            "Population",
            "Cases_Per_100k"
        ]
    ],
    use_container_width=True,
    hide_index=True
)

# --------------------------------------------------
# DOWNLOAD DATA
# --------------------------------------------------

st.subheader("Download Data")

csv = filtered.to_csv(index=False).encode("utf-8")

st.download_button(
    "Download County Data (CSV)",
    csv,
    "us_county_measles_data.csv",
    "text/csv"
)

st.caption(
    "Source: Johns Hopkins University measles surveillance data "
    "and U.S. Census Bureau population estimates. "
    "Unmatched counties are excluded from the map and summary metrics."
)
