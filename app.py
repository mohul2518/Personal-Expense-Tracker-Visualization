
import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

from src.report import (
    load_report_data,
    generate_excel,
    generate_pdf,
)


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent
DB_PATH = PROJECT_DIR / "db" / "expenses.db"
EXPORT_DIR = PROJECT_DIR / "exports"

EXPORT_DIR.mkdir(exist_ok=True)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Personal Expense Tracker",
    page_icon="💰",
    layout="wide"
)


# --------------------------------------------------
# ROYAL BLUE CUSTOM DESIGN
# --------------------------------------------------

st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #F3F6FC;
}

/* Main content spacing */
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* Headings */
h1, h2, h3 {
    color: #102A56 !important;
    font-weight: 700;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #102A56,
        #173D78
    );
}

[data-testid="stSidebar"] * {
    color: white !important;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: linear-gradient(
        135deg,
        #173D78,
        #2856A0
    );
    padding: 22px;
    border-radius: 14px;
    box-shadow: 0 4px 12px rgba(16, 42, 86, 0.15);
}

[data-testid="stMetricLabel"] {
    color: #DCE8FF !important;
}

[data-testid="stMetricValue"] {
    color: white !important;
    font-weight: bold;
}

/* Buttons */
.stButton > button {
    background-color: #173D78;
    color: white;
    border: none;
    border-radius: 9px;
    padding: 10px 18px;
    font-weight: 600;
}

.stButton > button:hover {
    background-color: #2856A0;
    color: white;
    border: 1px solid #8EACDF;
}

/* Download buttons */
.stDownloadButton > button {
    background-color: #214D91;
    color: white;
    border-radius: 9px;
    border: none;
    font-weight: 600;
}

.stDownloadButton > button:hover {
    background-color: #102A56;
    color: white;
}

/* Tables */
[data-testid="stDataFrame"] {
    border: 1px solid #D6E0F0;
    border-radius: 10px;
}

/* Other elements */
hr {
    border-color: #D6E0F0;
}

.stAlert {
    border-radius: 10px;
}

.stSelectbox > div > div {
    border-radius: 9px;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():
    return sqlite3.connect(DB_PATH)


# --------------------------------------------------
# GET AVAILABLE MONTHS
# --------------------------------------------------

def get_available_months():

    with get_connection() as conn:

        query = """
        SELECT DISTINCT substr(tx_date, 1, 7) AS month
        FROM transactions
        ORDER BY month DESC
        """

        df = pd.read_sql_query(query, conn)

    return df["month"].tolist()


# --------------------------------------------------
# LOAD TRANSACTIONS
# --------------------------------------------------

def load_transactions(month):

    with get_connection() as conn:

        query = """
        SELECT
            t.id AS ID,
            t.tx_date AS Date,
            c.name AS Category,
            t.description AS Description,
            t.amount AS Amount,
            t.payment_method AS Payment,
            t.transaction_type AS Type

        FROM transactions t

        LEFT JOIN categories c
        ON t.category_id = c.id

        WHERE substr(t.tx_date, 1, 7) = ?

        ORDER BY t.tx_date DESC
        """

        df = pd.read_sql_query(
            query,
            conn,
            params=(month,)
        )

    return df


# --------------------------------------------------
# LOAD BUDGETS
# --------------------------------------------------

def load_budgets(month):

    with get_connection() as conn:

        query = """
        SELECT
            category_name AS Category,
            limit_amount AS Budget

        FROM budgets

        WHERE month = ?
        """

        df = pd.read_sql_query(
            query,
            conn,
            params=(month,)
        )

    return df



# --------------------------------------------------
# DASHBOARD HEADER
# --------------------------------------------------

st.markdown("""
<div style="background: linear-gradient(120deg, #102A56, #2856A0); padding: 30px; border-radius: 18px; margin-bottom: 25px;">
<h1 style="color: white !important; font-size: 34px; margin-bottom: 5px;">💰 Personal Expense Tracker</h1>
<p style="color: #DCE8FF; font-size: 16px; margin-bottom: 0;">Manage your money. Track your expenses. Make smarter financial decisions.</p>
</div>
""", unsafe_allow_html=True)

# --------------------------------------------------
# CHECK DATABASE
# --------------------------------------------------

if not DB_PATH.exists():

    st.error("Database not found. Please complete the database setup first.")
    st.stop()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("💙 Expense Tracker")

st.sidebar.markdown("---")

st.sidebar.subheader("Dashboard Settings")

months = get_available_months()

if not months:

    st.warning("No transactions found in the database.")
    st.stop()


selected_month = st.sidebar.selectbox(
    "Select Month",
    months
)

st.sidebar.markdown("---")

st.sidebar.markdown("""
### 📌 Features

- Expense Analysis
- Income Tracking
- Budget Monitoring
- Spending Trends
- Excel Reports
- PDF Reports
""")

st.sidebar.markdown("---")

st.sidebar.caption("Personal Expense Tracker | Python Project")


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

transactions = load_transactions(selected_month)

budgets = load_budgets(selected_month)

try:
    report_data = load_report_data(selected_month)
except Exception as error:
    st.error(f"Unable to load report data: {error}")
    st.stop()


if transactions.empty:

    st.warning("No transactions available for this month.")
    st.stop()


# --------------------------------------------------
# FINANCIAL CALCULATIONS
# --------------------------------------------------

transactions["Amount"] = pd.to_numeric(
    transactions["Amount"],
    errors="coerce"
).fillna(0)


income = transactions.loc[
    transactions["Type"].str.lower() == "income",
    "Amount"
].sum()


expenses = transactions.loc[
    transactions["Type"].str.lower() == "expense",
    "Amount"
].sum()


savings = income - expenses

transaction_count = len(transactions)


# --------------------------------------------------
# FINANCIAL SUMMARY
# --------------------------------------------------

st.subheader("📊 Financial Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "💚 Total Income",
        f"₹{income:,.2f}"
    )

with col2:
    st.metric(
        "🔴 Total Expenses",
        f"₹{expenses:,.2f}"
    )

with col3:
    st.metric(
        "💙 Savings",
        f"₹{savings:,.2f}"
    )

with col4:
    st.metric(
        "🧾 Transactions",
        transaction_count
    )


st.markdown("---")


# --------------------------------------------------
# EXPENSE ANALYSIS
# --------------------------------------------------

st.subheader("📈 Expense Analysis")

expense_data = transactions[
    transactions["Type"].str.lower() == "expense"
].copy()


if not expense_data.empty:

    category_data = (
        expense_data
        .groupby("Category")["Amount"]
        .sum()
        .sort_values(ascending=False)
    )

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:

        st.markdown("#### Category-wise Spending")

        st.bar_chart(category_data)

    with chart_col2:

        st.markdown("#### Daily Spending Trend")

        daily_data = (
            expense_data
            .groupby("Date")["Amount"]
            .sum()
        )

        daily_data.index = pd.to_datetime(
            daily_data.index,
            errors="coerce"
        )

        daily_data = daily_data.sort_index()

        st.line_chart(daily_data)

else:

    st.info("No expense records available for this month.")


st.markdown("---")


# --------------------------------------------------
# MONTHLY BUDGET MONITORING
# --------------------------------------------------

st.subheader("🎯 Monthly Budget Monitoring")

if not budgets.empty:

    category_spending = (
        expense_data
        .groupby("Category")["Amount"]
        .sum()
        .to_dict()
    )

    for _, budget in budgets.iterrows():

        category = budget["Category"]

        budget_limit = float(budget["Budget"])

        spent = float(
            category_spending.get(category, 0)
        )

        remaining = budget_limit - spent

        percentage = (
            spent / budget_limit
            if budget_limit > 0
            else 0
        )

        percentage = max(0, percentage)

        st.markdown(f"**{category}**")

        st.progress(
            min(percentage, 1.0)
        )

        st.write(
            f"Spent: ₹{spent:,.2f} | "
            f"Budget: ₹{budget_limit:,.2f} | "
            f"Remaining: ₹{remaining:,.2f}"
        )

        if percentage >= 1:

            st.error(
                f"🚨 Budget exceeded for {category}!"
            )

        elif percentage >= 0.80:

            st.warning(
                f"⚠️ You have used {percentage * 100:.1f}% "
                f"of your {category} budget."
            )

        else:

            st.success(
                f"✅ You are within your {category} budget."
            )

        st.markdown("")

else:

    st.info(
        "No budgets have been set for this month. "
        "Use the budget management module to add budgets."
    )


st.markdown("---")


# --------------------------------------------------
# TRANSACTION HISTORY
# --------------------------------------------------

st.subheader("📋 Transaction History")

filter_type = st.selectbox(
    "Filter Transactions",
    ["All", "Income", "Expense"]
)

filtered_transactions = transactions.copy()

if filter_type != "All":

    filtered_transactions = filtered_transactions[
        filtered_transactions["Type"].str.lower()
        == filter_type.lower()
    ]


st.dataframe(
    filtered_transactions,
    use_container_width=True,
    hide_index=True
)


st.markdown("---")


# --------------------------------------------------
# REPORT GENERATION
# --------------------------------------------------

st.subheader("📥 Download Financial Reports")

st.write(
    "Generate professional Excel and PDF reports "
    "for your selected month."
)

report_col1, report_col2 = st.columns(2)


with report_col1:

    if st.button(
        "📊 Generate Excel Report",
        use_container_width=True
    ):

        try:

            excel_path = generate_excel(selected_month)

            with open(excel_path, "rb") as file:

                st.download_button(
                    label="⬇️ Download Excel Report",
                    data=file,
                    file_name=Path(excel_path).name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

        except Exception as error:

            st.error(
                f"Excel report generation failed: {error}"
            )


with report_col2:

    if st.button(
        "📄 Generate PDF Report",
        use_container_width=True
    ):

        try:

            pdf_path = generate_pdf(selected_month)

            with open(pdf_path, "rb") as file:

                st.download_button(
                    label="⬇️ Download PDF Report",
                    data=file,
                    file_name=Path(pdf_path).name,
                    mime="application/pdf",
                    use_container_width=True
                )

        except Exception as error:

            st.error(
                f"PDF report generation failed: {error}"
            )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

st.markdown("""
<div style="
    text-align: center;
    color: #52698D;
    padding: 15px;
">

    <b>Personal Expense Tracker</b><br>
    Built using Python, Streamlit, Pandas and SQLite<br>
    <small>Track Smart. Spend Wisely. Save More.</small>

</div>
""", unsafe_allow_html=True)
