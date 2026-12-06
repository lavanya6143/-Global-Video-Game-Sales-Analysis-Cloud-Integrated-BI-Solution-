import glob

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Video Game Sales Insights", page_icon="🎮", layout="wide")


@st.cache_data
def load_data():
    files = [f for f in glob.glob("*.csv") if "correction" not in f.lower()]
    if not files:
        return None, None
    path = sorted(files)[0]
    return pd.read_csv(path), path


def find_col(df, *names):
    lookup = {c.lower().replace(" ", "_"): c for c in df.columns}
    for n in names:
        if n in lookup:
            return lookup[n]
    return None


st.title("🎮 Regional Video Game Sales Insights")
st.caption("Interactive analysis of video game sales by genre, platform and region.")

df, path = load_data()
if df is None:
    st.error("No CSV file found in the repository. Upload your data file next to streamlit_app.py.")
    st.stop()

genre = find_col(df, "genre")
platform = find_col(df, "platform")
year = find_col(df, "year", "year_of_release")
name = find_col(df, "name", "title")
region_cols = [c for c in (find_col(df, "na_sales"), find_col(df, "eu_sales"),
                           find_col(df, "jp_sales"), find_col(df, "other_sales")) if c]
global_col = find_col(df, "global_sales")

for c in region_cols + ([global_col] if global_col else []):
    df[c] = pd.to_numeric(df[c], errors="coerce")
if year:
    df[year] = pd.to_numeric(df[year], errors="coerce")

if not region_cols:
    st.warning("I could not find regional sales columns. These are the columns in your file:")
    st.write(list(df.columns))
    st.dataframe(df.head(50))
    st.stop()

if not global_col:
    global_col = "Global_Sales (calculated)"
    df[global_col] = df[region_cols].sum(axis=1)

# ---------- Sidebar filters ----------
st.sidebar.header("Filters")
if genre:
    genres = sorted(df[genre].dropna().unique())
    chosen_genres = st.sidebar.multiselect("Genre", genres, default=genres)
    df = df[df[genre].isin(chosen_genres)]
if platform:
    platforms = sorted(df[platform].dropna().unique())
    chosen_platforms = st.sidebar.multiselect("Platform", platforms, default=platforms)
    df = df[df[platform].isin(chosen_platforms)]
if year and df[year].notna().any():
    lo, hi = int(df[year].min()), int(df[year].max())
    if lo < hi:
        yr = st.sidebar.slider("Year", lo, hi, (lo, hi))
        df = df[df[year].between(yr[0], yr[1])]

if df.empty:
    st.info("No data for the selected filters.")
    st.stop()

# ---------- KPIs ----------
k1, k2, k3 = st.columns(3)
k1.metric("Total global sales", f"{df[global_col].sum():,.1f}")
k2.metric("Number of games", f"{len(df):,}")
if genre:
    k3.metric("Top genre", df.groupby(genre)[global_col].sum().idxmax())

# ---------- Sales by region ----------
st.subheader("Sales by region")
region_totals = df[region_cols].sum().reset_index()
region_totals.columns = ["Region", "Sales"]
st.plotly_chart(px.bar(region_totals, x="Region", y="Sales", color="Region"),
                width="stretch")

# ---------- Genre radar by region ----------
if genre:
    st.subheader("Genre popularity by region (radar)")
    region = st.selectbox("Choose a region", region_cols + [global_col])
    by_genre = df.groupby(genre)[region].sum().reset_index()
    fig = px.line_polar(by_genre, r=region, theta=genre, line_close=True)
    fig.update_traces(fill="toself")
    st.plotly_chart(fig, width="stretch")

# ---------- Sales over time ----------
if year and df[year].notna().any():
    st.subheader("Global sales over time")
    by_year = df.groupby(year)[global_col].sum().reset_index()
    st.plotly_chart(px.line(by_year, x=year, y=global_col, markers=True),
                    width="stretch")

# ---------- Top games ----------
if name:
    st.subheader("Top 10 games by global sales")
    cols = [c for c in [name, platform, genre, year, global_col] if c]
    st.dataframe(df.nlargest(10, global_col)[cols], width="stretch")

with st.expander("Show data"):
    st.write(f"Source file: {path}")
    st.dataframe(df)
