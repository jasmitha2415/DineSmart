
import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from pathlib import Path

# ---------------- CONFIG ----------------

st.set_page_config(
    page_title="DineSmart | Restaurant Intelligence",
    page_icon="🍽️",
    layout="wide"
)

# ---------------- DARK THEME CSS ----------------


st.markdown("""
<style>

/* Main background */
.stApp {
    background: #080B12;
    color: #F5F7FF;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #111827;
}

/* Main title */
h1 {
    font-size: 42px !important;
    color: #FFFFFF !important;
    font-weight: 800 !important;
}

/* Section headings */
h2 {
    font-size: 30px !important;
    color: #35E0C1 !important;
    font-weight: 750 !important;
}

/* Smaller headings */
h3 {
    font-size: 23px !important;
    color: #A78BFA !important;
    font-weight: 700 !important;
}

/* Normal text */
p, label, li, span {
    color: #E2E8F0;
}

/* Captions */
[data-testid="stCaptionContainer"] {
    color: #AAB6CC !important;
    font-size: 15px !important;
}

/* KPI cards */
div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #172238, #111827);
    border: 1px solid #344563;
    padding: 22px;
    border-radius: 16px;
}

div[data-testid="stMetricLabel"] {
    color: #C5D0E5 !important;
    font-size: 16px !important;
}

div[data-testid="stMetricValue"] {
    color: #35E0C1 !important;
    font-size: 30px !important;
    font-weight: 800 !important;
}

/* Sidebar text */
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p {
    color: #F1F5F9 !important;
    font-size: 15px !important;
}

/* Expanders */
[data-testid="stExpander"] {
    border: 1px solid #344563;
    border-radius: 12px;
}

/* Main spacing */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

</style>
""", unsafe_allow_html=True)


# ---------------- DATABASE ----------------

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "sql" / "dinesmart.db"

@st.cache_data
def load_data():
    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        o.order_id,
        o.order_date,
        o.order_time,
        m.item_name,
        m.category,
        m.price AS revenue
    FROM order_details AS o
    JOIN menu_items AS m
    ON o.item_id = m.menu_item_id
    """

    data = pd.read_sql_query(query, conn)
    conn.close()

    data["order_date"] = pd.to_datetime(
        data["order_date"], errors="coerce"
    )

    data["revenue"] = pd.to_numeric(
        data["revenue"], errors="coerce"
    )

    data = data.dropna(
        subset=["order_date", "revenue", "item_name", "category"]
    )

    data["month"] = data["order_date"].dt.strftime("%b")
    data["day"] = data["order_date"].dt.day_name()

    data["order_hour"] = pd.to_datetime(
        data["order_time"].astype(str),
        errors="coerce"
    ).dt.hour

    return data


df = load_data()

# ---------------- HEADER ----------------

st.title("🍽️ DineSmart")
st.markdown(
    "### RESTAURANT BUSINESS INTELLIGENCE PLATFORM"
)

st.caption(
    "Understand sales • Discover customer ordering patterns • Improve menu performance"
)

st.divider()

# ---------------- SIDEBAR ----------------

st.sidebar.title("⚙️ Dashboard Controls")

st.sidebar.markdown("### Date Range")

min_date = df["order_date"].min().date()
max_date = df["order_date"].max().date()

date_range = st.sidebar.date_input(
    "Choose dates",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

all_categories = sorted(df["category"].unique())

selected_categories = st.sidebar.multiselect(
    "Food Categories",
    all_categories,
    default=all_categories
)

# ---------------- FILTER ----------------

if len(date_range) == 2:
    start_date, end_date = date_range

    filtered_df = df[
        (df["order_date"].dt.date >= start_date) &
        (df["order_date"].dt.date <= end_date) &
        (df["category"].isin(selected_categories))
    ].copy()
else:
    filtered_df = df.iloc[0:0].copy()

if filtered_df.empty:
    st.warning("No data available for these filters.")
    st.stop()

# ---------------- KPI SECTION ----------------

st.subheader("📊 Restaurant Performance Overview")

total_revenue = filtered_df["revenue"].sum()
total_orders = filtered_df["order_id"].nunique()
items_sold = len(filtered_df)
average_order_value = (
    total_revenue / total_orders if total_orders else 0
)

k1, k2, k3, k4 = st.columns(4)

k1.metric("💰 Total Revenue", f"${total_revenue:,.2f}")
k2.metric("🧾 Total Orders", f"{total_orders:,}")
k3.metric("🍔 Items Sold", f"{items_sold:,}")
k4.metric("📈 Average Order Value", f"${average_order_value:,.2f}")

st.divider()

# ---------------- CHART COLOURS ----------------

palette = [
    "#00D4FF",
    "#FF4B91",
    "#A78BFA",
    "#FFC857",
    "#35E0C1",
    "#FF7A45",
    "#7C9CFF"
]

# ---------------- CATEGORY ANALYSIS ----------------

st.subheader("🍕 Category Performance")

category_revenue = (
    filtered_df.groupby("category")["revenue"]
    .sum()
    .sort_values(ascending=False)
    .reset_index()
)

category_orders = (
    filtered_df.groupby("category")
    .size()
    .reset_index(name="orders")
)

left, right = st.columns(2)

with left:
    fig = px.pie(
        category_revenue,
        names="category",
        values="revenue",
        hole=0.55,
        title="Revenue Share by Category",
        color_discrete_sequence=palette
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.pie(
        category_orders,
        names="category",
        values="orders",
        hole=0.55,
        title="Order Share by Category",
        color_discrete_sequence=palette
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------- MENU ANALYSIS ----------------

st.subheader("🔥 Menu Item Performance")

item_analysis = (
    filtered_df.groupby("item_name")
    .agg(
        orders=("item_name", "count"),
        revenue=("revenue", "sum")
    )
    .reset_index()
)

left, right = st.columns(2)

with left:
    top_items = item_analysis.nlargest(10, "orders")

    fig = px.bar(
        top_items.sort_values("orders"),
        x="orders",
        y="item_name",
        orientation="h",
        title="Top 10 Most Ordered Dishes",
        color="orders",
        color_continuous_scale="teal"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig, use_container_width=True)

with right:
    revenue_items = item_analysis.nlargest(10, "revenue")

    fig = px.bar(
        revenue_items.sort_values("revenue"),
        x="revenue",
        y="item_name",
        orientation="h",
        title="Top 10 Revenue Generating Dishes",
        color="revenue",
        color_continuous_scale="sunset"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------- SALES TRENDS ----------------

st.subheader("📅 Restaurant Sales Trends")

daily_revenue = (
    filtered_df.groupby(filtered_df["order_date"].dt.date)["revenue"]
    .sum()
    .reset_index()
)

daily_revenue.columns = ["Date", "Revenue"]

fig = px.area(
    daily_revenue,
    x="Date",
    y="Revenue",
    title="Daily Revenue Trend",
    color_discrete_sequence=["#00D4FF"]
)

fig.update_layout(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)"
)

st.plotly_chart(fig, use_container_width=True)

# ---------------- DAY ANALYSIS ----------------

left, right = st.columns(2)

with left:
    day_revenue = (
        filtered_df.groupby("day")["revenue"]
        .sum()
        .reindex([
            "Monday", "Tuesday", "Wednesday",
            "Thursday", "Friday", "Saturday", "Sunday"
        ])
        .dropna()
        .reset_index()
    )

    fig = px.bar(
        day_revenue,
        x="day",
        y="revenue",
        title="Revenue by Day of Week",
        color="revenue",
        color_continuous_scale="viridis"
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig, use_container_width=True)

with right:
    if filtered_df["order_hour"].notna().any():
        hourly = (
            filtered_df.dropna(subset=["order_hour"])
            .groupby("order_hour")
            .size()
            .reset_index(name="orders")
        )

        fig = px.bar(
            hourly,
            x="order_hour",
            y="orders",
            title="Orders by Hour of Day",
            color="orders",
            color_continuous_scale="plasma"
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Order time data is unavailable.")

st.divider()

# ---------------- BUSINESS INSIGHTS ----------------

st.subheader("🧠 Automated Business Insights")

best_category = category_revenue.iloc[0]["category"]
best_dish = item_analysis.sort_values(
    "orders", ascending=False
).iloc[0]["item_name"]

highest_revenue_dish = item_analysis.sort_values(
    "revenue", ascending=False
).iloc[0]["item_name"]

i1, i2, i3 = st.columns(3)

i1.info(f"🏆 **Top Revenue Category**\n\n{best_category}")

i2.success(f"🔥 **Most Ordered Dish**\n\n{best_dish}")

i3.warning(
    f"💎 **Highest Revenue Dish**\n\n{highest_revenue_dish}"
)

# ---------------- DETAILED TABLE ----------------

st.divider()

st.subheader("📋 Detailed Restaurant Data")

with st.expander("Explore all filtered transactions"):
    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )

with st.expander("Download filtered data"):
    csv = filtered_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download CSV",
        data=csv,
        file_name="dinesmart_report.csv",
        mime="text/csv"
    )

st.divider()

st.caption(
    "DineSmart | Restaurant Business Intelligence | Built with Python, Pandas, SQL & Streamlit"
)
