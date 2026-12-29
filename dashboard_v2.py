
import csv
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from agent import run_agent


# --------------------------------------------------
# 1. APP CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "olist.db"
LOG_PATH = BASE_DIR / "logs" / "queries.csv"

st.set_page_config(
    page_title="AI-Powered E-commerce Analytics Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# 2. CUSTOM DESIGN
# --------------------------------------------------

st.markdown("""
<style>
    .stApp {
        background-color: #F5F7FB;
    }

    [data-testid="stSidebar"] {
        background-color: #111827;
    }

    [data-testid="stSidebar"] * {
        color: #F9FAFB;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    [data-testid="stMetric"] {
        background: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #E5E7EB;
    }

    div[data-testid="stMetricValue"] {
        color: #111827;
        font-weight: 700;
    }

    h1, h2, h3 {
        color: #111827;
    }

    .subtitle {
        color: #64748B;
        font-size: 14px;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# 3. DATABASE CONNECTION
# --------------------------------------------------

def get_connection():
    return sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True
    )


def read_data(query):
    with get_connection() as conn:
        return pd.read_sql_query(query, conn)


# --------------------------------------------------
# 4. LOAD BUSINESS DATA
# --------------------------------------------------

@st.cache_data
def load_kpis():
    query = """
    SELECT
        (SELECT COUNT(*) FROM orders) AS total_orders,
        (SELECT COUNT(DISTINCT customer_unique_id)
         FROM customers) AS unique_customers,
        (SELECT ROUND(SUM(price), 2)
         FROM order_items) AS item_revenue,
        (SELECT COUNT(*)
         FROM orders
         WHERE order_status = 'delivered') AS delivered_orders
    """
    return read_data(query)


@st.cache_data
def load_monthly_data():
    query = """
    SELECT
        SUBSTR(o.order_purchase_timestamp, 1, 7) AS month,
        COUNT(DISTINCT o.order_id) AS total_orders,
        ROUND(SUM(oi.price), 2) AS revenue
    FROM orders o
    JOIN order_items oi
        ON o.order_id = oi.order_id
    GROUP BY month
    ORDER BY month
    """
    return read_data(query)


@st.cache_data
def load_order_status():
    query = """
    SELECT
        order_status,
        COUNT(*) AS total_orders
    FROM orders
    GROUP BY order_status
    ORDER BY total_orders DESC
    """
    return read_data(query)


@st.cache_data
def load_categories():
    query = """
    SELECT
        COALESCE(
            t.product_category_name_english,
            p.product_category_name,
            'Unknown'
        ) AS category,
        ROUND(SUM(oi.price), 2) AS revenue
    FROM order_items oi
    JOIN products p
        ON oi.product_id = p.product_id
    LEFT JOIN product_category_name_translation t
        ON p.product_category_name = t.product_category_name
    GROUP BY category
    ORDER BY revenue DESC
    LIMIT 10
    """
    return read_data(query)


@st.cache_data
def load_delivery_data():
    query = """
    SELECT
        CASE
            WHEN order_delivered_customer_date
                 <= order_estimated_delivery_date
            THEN 'On time'
            ELSE 'Late'
        END AS delivery_status,
        COUNT(*) AS total_orders
    FROM orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL
    GROUP BY delivery_status
    """
    return read_data(query)


# --------------------------------------------------
# 5. QUERY HISTORY
# --------------------------------------------------

def save_query(question, output):
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    new_file = not LOG_PATH.exists()

    with LOG_PATH.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        if new_file:
            writer.writerow([
                "time", "question", "sql",
                "attempts", "seconds", "error"
            ])

        writer.writerow([
            datetime.now().isoformat(timespec="seconds"),
            question,
            output["sql"],
            output["attempts"],
            round(output["seconds"], 2),
            output["error"] or ""
        ])


def load_query_history():
    if not LOG_PATH.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(LOG_PATH).tail(20).iloc[::-1]
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame()


# --------------------------------------------------
# 6. SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.title("📊 AI E-COMMERCE")
    st.caption("E-COMMERCE ANALYTICS PLATFORM")

    st.divider()

    st.markdown("### Dashboard")
    st.markdown("Business performance")
    st.markdown("Revenue analytics")
    st.markdown("Customer insights")

    st.divider()

    st.markdown("### AI ENGINE")
    st.markdown("Qwen2.5-Coder:7b")
    st.caption("Powered locally by Ollama")

    st.divider()

    st.caption("DATA SOURCE")
    st.caption("Olist Brazilian E-commerce")
    st.caption("SQLite database")


# --------------------------------------------------
# 7. HEADER
# --------------------------------------------------

st.title("AI-Powered E-commerce Analytics Platform")

st.markdown(
    '<p class="subtitle">'
    'Business intelligence • E-commerce performance • AI-powered SQL'
    '</p>',
    unsafe_allow_html=True
)

st.divider()


# --------------------------------------------------
# 8. OVERVIEW KPI CARDS
# --------------------------------------------------

try:
    kpis = load_kpis().iloc[0]

    total_orders = int(kpis["total_orders"])
    customers = int(kpis["unique_customers"])
    revenue = float(kpis["item_revenue"] or 0)
    delivered = int(kpis["delivered_orders"])

    aov = revenue / total_orders if total_orders else 0
    delivery_rate = (
        delivered / total_orders * 100 if total_orders else 0
    )

    st.subheader("Business Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Orders", f"{total_orders:,}")
    c2.metric("Unique Customers", f"{customers:,}")
    c3.metric("Item Revenue", f"R$ {revenue:,.2f}")
    c4.metric("Average Order Value", f"R$ {aov:,.2f}")

    st.caption(
        f"Delivered orders: {delivered:,} "
        f"({delivery_rate:.1f}% of all orders)"
    )

except Exception as error:
    st.error(f"Unable to load business KPIs: {error}")


# --------------------------------------------------
# 9. ANALYTICS TABS
# --------------------------------------------------

overview_tab, product_tab, delivery_tab, ai_tab, history_tab = st.tabs([
    "📈 Revenue & Orders",
    "🛍️ Products",
    "🚚 Delivery",
    "🤖 AI Assistant",
    "🕘 Query History"
])


# --------------------------------------------------
# 10. REVENUE AND ORDER ANALYTICS
# --------------------------------------------------

with overview_tab:
    st.subheader("Monthly Business Performance")

    try:
        monthly = load_monthly_data()

        if not monthly.empty:
            left, right = st.columns(2)

            with left:
                revenue_chart = px.line(
                    monthly,
                    x="month",
                    y="revenue",
                    markers=True,
                    title="Monthly Item Revenue",
                    labels={
                        "month": "Month",
                        "revenue": "Revenue (R$)"
                    }
                )
                revenue_chart.update_layout(
                    plot_bgcolor="white",
                    paper_bgcolor="white"
                )
                st.plotly_chart(
                    revenue_chart,
                    use_container_width=True
                )

            with right:
                orders_chart = px.bar(
                    monthly,
                    x="month",
                    y="total_orders",
                    title="Monthly Orders",
                    labels={
                        "month": "Month",
                        "total_orders": "Orders"
                    }
                )
                orders_chart.update_layout(
                    plot_bgcolor="white",
                    paper_bgcolor="white"
                )
                st.plotly_chart(
                    orders_chart,
                    use_container_width=True
                )

            st.markdown("#### Monthly Data")
            st.dataframe(
                monthly,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Download Monthly Report CSV",
                monthly.to_csv(index=False).encode("utf-8"),
                "olist_monthly_report.csv",
                "text/csv"
            )

    except Exception as error:
        st.error(f"Unable to load monthly analytics: {error}")

    st.markdown("#### Order Status")

    try:
        status = load_order_status()

        status_chart = px.pie(
            status,
            names="order_status",
            values="total_orders",
            hole=0.55,
            title="Order Status Distribution"
        )

        st.plotly_chart(
            status_chart,
            use_container_width=True
        )

    except Exception as error:
        st.error(f"Unable to load order status: {error}")


# --------------------------------------------------
# 11. PRODUCT ANALYTICS
# --------------------------------------------------

with product_tab:
    st.subheader("Top Product Categories")

    try:
        categories = load_categories()

        category_chart = px.bar(
            categories.sort_values("revenue"),
            x="revenue",
            y="category",
            orientation="h",
            title="Top 10 Categories by Item Revenue",
            labels={
                "revenue": "Revenue (R$)",
                "category": "Product Category"
            }
        )

        st.plotly_chart(
            category_chart,
            use_container_width=True
        )

        st.dataframe(
            categories,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Category Report",
            categories.to_csv(index=False).encode("utf-8"),
            "olist_category_report.csv",
            "text/csv"
        )

    except Exception as error:
        st.error(f"Unable to load product analytics: {error}")


# --------------------------------------------------
# 12. DELIVERY ANALYTICS
# --------------------------------------------------

with delivery_tab:
    st.subheader("Delivery Performance")

    try:
        delivery = load_delivery_data()

        if not delivery.empty:
            total = delivery["total_orders"].sum()

            delivery["percentage"] = (
                delivery["total_orders"] / total * 100
            )

            left, right = st.columns(2)

            with left:
                delivery_chart = px.pie(
                    delivery,
                    names="delivery_status",
                    values="total_orders",
                    hole=0.55,
                    title="On-time vs Late Deliveries"
                )
                st.plotly_chart(
                    delivery_chart,
                    use_container_width=True
                )

            with right:
                st.dataframe(
                    delivery,
                    use_container_width=True,
                    hide_index=True
                )

            st.caption(
                "Based on delivered orders with both actual and "
                "estimated delivery dates."
            )

        else:
            st.info("No delivery records available.")

    except Exception as error:
        st.error(f"Unable to load delivery analytics: {error}")


# --------------------------------------------------
# 13. AI NATURAL LANGUAGE SQL ASSISTANT
# --------------------------------------------------

with ai_tab:
    st.subheader("Ask Your Data")

    st.caption(
        "Ask business questions in plain English. "
        "Qwen generates SQL and your existing agent executes it."
    )

    examples = [
        "What are the top 10 product categories by revenue?",
        "Show monthly revenue trends.",
        "Which order statuses have the most orders?",
        "What is the average order value?",
        "Which states have the highest number of customers?"
    ]

    with st.expander("Example questions"):
        for example in examples:
            st.write("•", example)

    with st.form("ai_query_form"):
        question = st.text_area(
            "Enter your business question",
            placeholder="Example: What are the top 10 product categories by revenue?"
        )

        submitted = st.form_submit_button(
            "Generate SQL and Run",
            type="primary",
            use_container_width=True
        )

    if submitted:
        if not question.strip():
            st.warning("Please enter a question.")

        else:
            with st.spinner("Qwen is generating and executing SQL..."):
                try:
                    output = run_agent(
                        question,
                        use_retrieval=True
                    )

                    save_query(question, output)

                    st.markdown("### Generated SQL")
                    st.code(output["sql"], language="sql")

                    m1, m2 = st.columns(2)
                    m1.metric("Attempts", output["attempts"])
                    m2.metric(
                        "Execution Time",
                        f"{output['seconds']:.2f} sec"
                    )

                    if output["error"]:
                        st.error(output["error"])

                    else:
                        result = output["result"]

                        st.success(
                            f"Query executed successfully. "
                            f"{len(result):,} rows returned."
                        )

                        st.markdown("### Query Results")
                        st.dataframe(
                            result,
                            use_container_width=True,
                            hide_index=True
                        )

                        # Automatic chart generation
                        if len(result.columns) >= 2 and len(result) > 1:
                            chart_data = result.copy()
                            x_col = chart_data.columns[0]
                            y_col = chart_data.columns[1]

                            if pd.api.types.is_numeric_dtype(chart_data[y_col]):
                                st.markdown("### Data Visualization")

                                if any(word in str(x_col).lower()
                                       for word in ["month", "date", "year", "time"]):
                                    chart_data[x_col] = chart_data[x_col].astype(str)
                                    fig = px.line(
                                        chart_data,
                                        x=x_col,
                                        y=y_col,
                                        markers=True,
                                        title=f"{y_col} Trend"
                                    )
                                else:
                                    chart_data = chart_data.sort_values(
                                        y_col, ascending=False
                                    )
                                    fig = px.bar(
                                        chart_data,
                                        x=x_col,
                                        y=y_col,
                                        title=f"{y_col} by {x_col}"
                                    )

                                st.plotly_chart(fig, width="stretch")

                        st.download_button(
                            "Download Results CSV",
                            result.to_csv(index=False).encode("utf-8"),
                            "ai_query_results.csv",
                            "text/csv"
                        )

                except Exception as error:
                    st.error(f"AI query failed: {error}")


# --------------------------------------------------
# 14. QUERY HISTORY
# --------------------------------------------------

with history_tab:
    st.subheader("Recent AI Queries")

    history = load_query_history()

    if history.empty:
        st.info("No query history available yet.")

    else:
        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# 15. FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Olist Analytics Intelligence | "
    "Python • SQLite • Streamlit • Plotly • "
    "Qwen2.5-Coder • Ollama"
)





# --------------------------------------------------
# 4. ACCESSIBILITY AND CONTRAST OVERRIDE
# --------------------------------------------------

st.markdown("""
<style>

/* Main dashboard text */
.stApp,
.stApp p,
.stApp label,
.stApp span,
.stApp li,
.stApp [data-testid="stMarkdownContainer"] {
    color: #1E293B !important;
}

/* Headings */
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4 {
    color: #0F172A !important;
    font-weight: 700 !important;
}

/* Captions and secondary text */
.stApp [data-testid="stCaptionContainer"] {
    color: #475569 !important;
}

/* KPI cards */
[data-testid="stMetric"] {
    background-color: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
}

[data-testid="stMetricLabel"] {
    color: #475569 !important;
}

[data-testid="stMetricValue"] {
    color: #0F172A !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    color: #334155 !important;
}

.stTabs [aria-selected="true"] {
    color: #B91C1C !important;
}

/* Plotly chart labels */
.js-plotly-plot .xtick text,
.js-plotly-plot .ytick text,
.js-plotly-plot .gtitle,
.js-plotly-plot .xtitle,
.js-plotly-plot .ytitle {
    fill: #334155 !important;
}

/* Dataframe */
[data-testid="stDataFrame"] {
    border: 1px solid #CBD5E1 !important;
}

/* Input fields */
.stTextInput label,
.stTextArea label {
    color: #1E293B !important;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SIDEBAR TEXT CONTRAST FIX
# --------------------------------------------------

st.markdown("""
<style>
.stApp [data-testid="stSidebar"] h1,
.stApp [data-testid="stSidebar"] h2,
.stApp [data-testid="stSidebar"] h3,
.stApp [data-testid="stSidebar"] p,
.stApp [data-testid="stSidebar"] span,
.stApp [data-testid="stSidebar"] label,
.stApp [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
    color: #F9FAFB !important;
}

.stApp [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #CBD5E1 !important;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# AI QUESTION INPUT CONTRAST FIX
# --------------------------------------------------

st.markdown("""
<style>
.stApp textarea,
.stApp input {
    color: #0F172A !important;
    background-color: #FFFFFF !important;
    -webkit-text-fill-color: #0F172A !important;
}

.stApp textarea::placeholder,
.stApp input::placeholder {
    color: #64748B !important;
    opacity: 1 !important;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# SQL CODE DISPLAY CONTRAST FIX
# --------------------------------------------------

st.markdown("""
<style>
.stApp pre,
.stApp code,
.stApp [data-testid="stCode"],
.stApp [data-testid="stCodeBlock"] {
    color: #F8FAFC !important;
    background-color: #1E293B !important;
}

.stApp pre *,
.stApp code * {
    color: #F8FAFC !important;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# CHART AND DOWNLOAD BUTTON CONTRAST FIX
# --------------------------------------------------

st.markdown("""
<style>
/* Chart text and labels */
.stApp .js-plotly-plot .plotly text {
    fill: #F8FAFC !important;
}

.stApp .js-plotly-plot .gtitle {
    fill: #FFFFFF !important;
}

.stApp .js-plotly-plot .xtitle,
.stApp .js-plotly-plot .ytitle {
    fill: #E2E8F0 !important;
}

/* CSV download buttons */
.stApp [data-testid="stDownloadButton"] button {
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    border: 1px solid #60A5FA !important;
    font-weight: 600 !important;
}

.stApp [data-testid="stDownloadButton"] button p,
.stApp [data-testid="stDownloadButton"] button span {
    color: #FFFFFF !important;
}

.stApp [data-testid="stDownloadButton"] button:hover {
    background-color: #1D4ED8 !important;
}
</style>
""", unsafe_allow_html=True)
