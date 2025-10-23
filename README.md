 Credit Card Statement Parser 

Project Overview:  Credit Card Statement Parser 

Credit Card Statement Analyzer is built  to deliver a robust, automated solution for one of the financial industry's most persistent data challenges: the chaotic variability of PDF credit card statements. This application is a production-grade system engineered to extract, structure, and analyze financial data with guaranteed reliability.

The core design principle is resilience. The multi-tiered extraction strategy ensures successful data capture, whether processing a flawless digital file or a poorly scanned document, ultimately transforming unstructured financial records into clean, actionable data for informed decision-making.

Key Differentiators

This project incorporates advanced technology to handle the unpredictability of real-world documents.

1. Zero-Fail Data Extraction

The extraction engine employs a cascading fallback system to ensure data capture, minimizing the chances of a "parsing failed" error:

Tier 1 (PyMuPDF - The Digital Fix): If the PDF is clean and text-searchable, this tier handles extraction quickly and perfectly.

Tier 2 (PyTesseract OCR - The Scanned Solution): If the document is detected as scanned or image-based, OCR kicks in to convert pixels into text.

Tier 3 (Gemini LLM Fallback - The Intelligent Backup): If complex layouts or unusual formatting confuse the first two tiers, the Gemini API analyzes the raw text, understands the financial context, and structures the output into precise JSON format. (Core logic handled by cc_parser.py).

Broad Issuer Coverage: The parser is designed with templates and heuristics to support statements from five major providers: American Express, Chase, Citibank, Capital One, and Bank of America.

2. Smart Financial Analytics

Beyond extraction, the tool provides immediate, valuable insights:

Automated Spending Breakdown: Transactions are instantly categorized (e.g., Travel, Dining, Groceries), providing a visual snapshot of monthly habits.

Heuristic Fraud Detection: The system flags anomalies based on predefined rules, alerting the user to potential issues like unusually high-value purchases or unexpected international fees.

3. Professional Frontend

Streamlit Web UI: The user interface (dashboard.py) is a clean, interactive dashboard that visualizes spending patterns and quickly highlights key financial metrics.

Core Data Extracted

The parser is configured to capture all essential summary data and detailed transactions:

Category

Data Point

Description

Example Value

Account Info

account_holder

The name on the card statement.

Jane Doe

Card Details

last_four

The last four digits of the account number.

**** 4012

Billing Cycle

statement_date

The final date of the statement period.

October 15, 2024

Financial Summary

total_balance

The total amount due for the current cycle.

$2,345.89

Transactions

transactions

A full list of line-item expenses (Date, Merchant, Amount, Category).

AMAZON.COM, 154.99, Shopping

Setup and Getting Started

Prerequisites

Before starting, ensure these are installed:

Python 3.8+

Git

Tesseract OCR: Required for the Tier 2 OCR functionality. The executable must be correctly added to the system's PATH.

Step 1: Clone and Prepare

Begin by cloning the project and preparing the directory:

# Clone the repository
git clone [https://github.com/harry3201/credit_card_parser](https://github.com/harry3201/credit_card_parser)
cd credit-card-parser



Step 2: Virtual Environment

Using a virtual environment prevents dependency conflicts with other projects.

# Create the environment
python -m venv .venv

# Activate the environment (select your shell):
# Windows Command Prompt (CMD):
.venv\Scripts\activate.bat

# Windows PowerShell:
. .\venv\Scripts\activate

# macOS/Linux (Bash):
source .venv/bin/activate



Step 3: Install Dependencies

With the environment active, install all required packages listed in requirements.txt:

pip install -r requirements.txt
# Alternatively, install manually if requirements.txt is not updated:
# pip install streamlit pandas plotly pymupdf pytesseract Pillow requests



Step 4: Configure Gemini API Key

This key is essential for the robust LLM Fallback (Tier 3) in cc_parser.py.

Get your key from Google AI Studio.

Set it as an environment variable in your active shell:

# Windows PowerShell (recommended for running Streamlit)
$env:GEMINI_API_KEY="YOUR_API_KEY_HERE"



Using the Analyzer

1. Launch the Dashboard

Ensure the virtual environment is active, and use the most reliable command to start the application:

# This command ensures the correct Python interpreter is used.
python -m streamlit run dashboard.py



2. Analysis Workflow

The app will open automatically in your web browser.

To Demo: Click the "Load Sample Analysis" button to instantly see the charts and reports populated with mock data.

To Use Real Data: Drag and drop your sample PDFs into the "Upload Credit Card Statement PDFs" box in the sidebar. The system will process the files and update the dashboard.

Need Help or Have Ideas?

This project is a personal demonstration of document intelligence. If you run into any setup issues or have ideas for new features, feel free to open an issue on GitHub!

License

This project is released under the MIT License.
