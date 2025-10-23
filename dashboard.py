import streamlit as st
import pandas as pd
import plotly.express as px
import json
from collections import defaultdict
import numpy as np

# --- 1. MOCK DATA (Simulates structured output from cc_parser.py) ---
# In a real application, this data would be dynamically loaded after running cc_parser.py
MOCK_API_RESPONSE = {
    "file": "./statements/chase_092024.pdf",
    "status": "Success",
    "source": "LLM Fallback",
    "data": {
        "account_holder": "Jane Doe",
        "card_variant": "Visa Sapphire Reserve",
        "last_four": "4012",
        "statement_date": "October 15, 2024",
        "statement_period": "Sep 16 - Oct 15, 2024",
        "due_date": "November 10, 2024",
        "total_balance": "2345.89",
        "minimum_payment": "55.00",
        "previous_balance": "1890.12",
        "transactions": [
            {"date": "Oct 16", "description": "AMAZON.COM", "amount": 154.99, "category": "Shopping"},
            {"date": "Oct 17", "description": "DELTA AIRLINES INC", "amount": 750.00, "category": "Travel"},
            {"date": "Oct 17", "description": "BLUE BOTTLE CAFE", "amount": 6.50, "category": "Dining"},
            {"date": "Oct 18", "description": "KROGER #1234", "amount": 98.23, "category": "Groceries"},
            {"date": "Oct 20", "description": "NETFLIX.COM MONTHLY", "amount": 22.99, "category": "Subscription"},
            {"date": "Oct 22", "description": "HOTEL MARRIOTT LONDON (FX)", "amount": 1120.00, "category": "Travel"},
            {"date": "Oct 25", "description": "PAYMENT THANK YOU", "amount": -1500.00, "category": "Payment/Credit"},
            {"date": "Oct 28", "description": "GAS CO UTILITY", "amount": 120.00, "category": "Utilities"},
            {"date": "Oct 30", "description": "INTERNATIONAL PURCHASE FEE", "amount": 33.18, "category": "Other"},
            {"date": "Nov 01", "description": "CRYPTO EXCHANGE DEPOSIT", "amount": 50.00, "category": "Other"},
            {"date": "Nov 02", "description": "BEST BUY ONLINE", "amount": 1050.00, "category": "Shopping"}
        ],
        "analytics_breakdown": [
            {"category": "Travel", "total_spent": 1870.00, "transaction_count": 2, "percentage": 53.9},
            {"category": "Shopping", "total_spent": 1204.99, "transaction_count": 2, "percentage": 34.7},
            {"category": "Groceries", "total_spent": 98.23, "transaction_count": 1, "percentage": 2.8},
            {"category": "Utilities", "total_spent": 120.00, "transaction_count": 1, "percentage": 3.5},
            {"category": "Dining", "total_spent": 6.50, "transaction_count": 1, "percentage": 0.2},
            {"category": "Subscription", "total_spent": 22.99, "transaction_count": 1, "percentage": 0.7},
            {"category": "Other", "total_spent": 83.18, "transaction_count": 2, "percentage": 2.4} 
        ],
        "fraud_flags": [
            "🚩 High Value Transaction: $1120.00 at HOTEL MARRIOTT LONDON (FX)",
            "🚩 High Value Transaction: $1050.00 at BEST BUY ONLINE",
            "⚠️ Multiple International Transactions (1 detected). Review activity."
        ]
    }
}

# --- 2. HELPER FUNCTIONS ---

def format_currency(amount_str):
    """Formats a string amount to a currency string."""
    try:
        amount = float(amount_str)
        # Use absolute value for display in metric cards
        return f"${abs(amount):,.2f}"
    except (ValueError, TypeError):
        return "$N/A"

def get_alert_icon_and_color(flag):
    """Determines the icon and color for fraud flags."""
    if "High Value" in flag:
        return "🚨", "bg-red-100 border-red-400 text-red-800"
    if "International" in flag or "Cash Advance" in flag:
        return "⚠️", "bg-yellow-100 border-yellow-400 text-yellow-800"
    return "💡", "bg-blue-100 border-blue-400 text-blue-800"

def create_spending_pie_chart(df_analytics, total_spent):
    """Creates an interactive Plotly Pie Chart for spending breakdown."""
    
    # Filter out categories with zero spent (like Payment/Credit)
    df_chart = df_analytics[df_analytics['total_spent'] > 0]
    
    if df_chart.empty:
        return None

    # Use a custom label combining category and percentage
    df_chart['display_label'] = df_chart.apply(
        lambda row: f"{row['category']} ({row['percentage']:.1f}%)", axis=1
    )

    fig = px.pie(
        df_chart,
        values='total_spent',
        names='display_label',
        title=f'Total Purchase Spending: {format_currency(total_spent)}',
        hole=0.4, # Doughnut appearance
        color_discrete_sequence=px.colors.qualitative.T10,
        height=450
    )
    
    fig.update_layout(
        margin=dict(t=50, b=0, l=0, r=0),
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
        title_font_size=18,
    )
    
    return fig

# --- 3. STREAMLIT APP LAYOUT ---

st.set_page_config(
    page_title="Credit Card Statement Analyzer",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("💳 Universal Credit Card Statement Analyzer")
st.markdown("Universal parsing with **LLM intelligence** and **smart analytics** for production-ready insights.")

# --- File Uploader Simulation ---
st.sidebar.header("📁 Statement Processor")
uploaded_files = st.sidebar.file_uploader(
    "Upload Credit Card Statement PDFs",
    type="pdf",
    accept_multiple_files=True,
    help="Simulates uploading files to be processed by cc_parser.py"
)

if uploaded_files or st.sidebar.button("Load Sample Analysis"):
    # In a real app, this logic would trigger the cc_parser.py script
    # For simulation, we use the mock response directly
    
    with st.spinner("Processing statements with Multi-Tier Extraction (Text -> OCR -> LLM Fallback)..."):
        # Simulated parsing results
        result_data = MOCK_API_RESPONSE['data']
        
    st.success(f"✅ Analysis Complete for {MOCK_API_RESPONSE['file'].split('/')[-1]}! Source: {MOCK_API_RESPONSE['source']}")
    
    # Extract data fields
    df_transactions = pd.DataFrame(result_data['transactions'])
    df_analytics = pd.DataFrame(result_data['analytics_breakdown'])
    fraud_flags = result_data['fraud_flags']
    
    # Calculate total purchase spending (excluding payments/credits)
    total_spent_str = df_analytics['total_spent'].sum()
    
    # --- 4. SUMMARY CARDS ---
    st.header("Financial Summary")
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Balance Due", format_currency(result_data['total_balance']), delta=f"Min: {format_currency(result_data['minimum_payment'])}")
    col2.metric("Payment Due Date", result_data['due_date'])
    col3.metric("Statement Date", result_data['statement_date'])
    col4.metric("Card Details", f"{result_data['card_variant']} (***{result_data['last_four']})")
    
    st.markdown("---")

    # --- 5. ANALYTICS & FRAUD ---
    st.header("Smart Spending Analytics")
    
    # Create main layout: Chart (2/3 width) and Fraud Flags (1/3 width)
    chart_col, fraud_col = st.columns([2, 1])

    with chart_col:
        # Spending Chart Visualization
        st.subheader("Spending Breakdown")
        fig = create_spending_pie_chart(df_analytics, total_spent_str)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No significant purchase spending detected to display a chart.")
            
    with fraud_col:
        st.subheader("🚨 Fraud & Alert Flags")
        if fraud_flags:
            for flag in fraud_flags:
                icon, css_class = get_alert_icon_and_color(flag)
                st.markdown(
                    f'<div class="p-3 mb-2 rounded-lg text-sm {css_class} border">'
                    f'**{icon}** {flag}'
                    f'</div>',
                    unsafe_allow_html=True
                )
        else:
            st.success("✅ No suspicious activity flagged.")
        
        st.subheader("Export Options")
        exp_col1, exp_col2, exp_col3 = st.columns(3)
        
        # Simulated Export Buttons
        exp_col1.button("JSON", help="Exports full structured data (simulated)")
        exp_col2.button("CSV", help="Exports flattened transaction data (simulated)")
        exp_col3.button("Excel", help="Exports data with charts (simulated)")


    st.markdown("---")

    # --- 6. DETAILED TRANSACTIONS ---
    st.header("Detailed Transactions")
    
    # Apply styling for transaction amounts (positive/negative)
    def style_amount(val):
        """Styles transaction amount based on sign (Red for purchases, Green for credits)."""
        color = 'red' if val > 0 else 'green'
        return f'color: {color}; font-weight: bold'

    # Filter out the "Payment/Credit" category from the table for a cleaner look
    df_display = df_transactions.copy()
    
    # Rename columns for presentation
    df_display.columns = ['Date', 'Merchant / Description', 'Amount', 'Category']
    
    # Apply formatting and styling
    st.dataframe(
        df_display.style.applymap(lambda x: style_amount(x) if isinstance(x, (int, float)) else '', subset=['Amount'])
                     .format({'Amount': '${:,.2f}'}),
        use_container_width=True,
        height=400 # Fixed height for better UI consistency
    )

# --- Initial Message ---
else:
    st.info("Upload statements using the panel on the left or click 'Load Sample Analysis' to see the dashboard features.")
    st.markdown("""
        ### Supported Features:
        * **Multi-Tier Extraction:** Handles digital, scanned, and complex PDF formats.
        * **Smart Analytics:** Automatic transaction categorization and spending charts.
        * **Fraud Detection:** Alerts for high-value transactions and unusual activity.
        * **Issuers:** Amex, Chase, Citi, Capital One, Bank of America (simulated support).
    """)
