

# **Universal Credit Card Statement Parser & Spending Analytics Dashboard**

A complete end-to-end system that extracts credit card transactions from PDFs using a hybrid **Heuristic + OCR + LLM-Fallback** pipeline, transforms them into structured data, and visualizes the results in a fully interactive **Streamlit financial analytics dashboard**.

This project is designed as a **resume-worthy demonstration of document intelligence**, financial data parsing, and rapid UI prototyping for fintech workflows.

---

# ✨ **Features**

### 🧠 **Hybrid Parsing Engine**

* **Regex-based heuristic extraction** for card number, statement period, bank type, and transaction tables.
* **OCR extraction via Tesseract** for scanned PDFs.
* **LLM fallback mode** (simulated API stub) for poorly formatted or unreadable statements.
* Automatic merging of heuristic and LLM results with priority rules.

### 🔍 **Transaction Understanding**

* Auto-categorizes transactions (food, travel, utilities, shopping, fuel, etc.)
* Fraud-flagging engine using anomaly rules:

  * abnormal amounts
  * duplicate transactions
  * time-based anomalies
  * out-of-pattern categories

### 📊 **Dashboard & Visual Reports**

Built using **Streamlit**:

* Monthly spending breakdown pie chart
* Category-wise expenditure bar/line graphs
* Card overview summary panel
* Fraud suspicion reports
* Transaction table with search + filtering
* “Load Sample Analysis” button for instant demo

---

# 🏗️ **Repository Structure**

```
credit_card_parser/
│── cc_parser.py             # Core extraction + analytics engine
│── dashboard.py             # Streamlit UI dashboard
│── README.md                # (This file)
│── requirements.txt         # Dependencies
│── sample_statements/       # (Optional) demo PDFs
│── utils/                   # (Optional extension) helper modules
```

---

# 🚀 **How It Works (High-Level Architecture)**

```
          ┌──────────────────┐
          │   Input PDFs     │
          └──────┬───────────┘
                 │
     ┌───────────▼───────────┐
     │   Heuristic Extractor │  (regex, prefix detection)
     └───────────┬───────────┘
                 │
      If fails ↓ │
     ┌───────────▼────────────┐
     │       OCR Engine       │  (pytesseract for scanned PDFs)
     └───────────┬────────────┘
                 │
      If fails ↓ │
     ┌───────────▼────────────┐
     │     LLM Fallback       │  (Simulated helper)
     └───────────┬────────────┘
                 │
     ┌───────────▼─────────────┐
     │  Transaction Analytics   │ (categorization, fraud checks)
     └───────────┬─────────────┘
                 │
     ┌───────────▼────────────┐
     │  Streamlit Dashboard   │
     └────────────────────────┘
```

---

# 💻 **Installation**

### 1. Clone the Repository

```bash
git clone https://github.com/harry3201/credit_card_parser.git
cd credit_card_parser
```

### 2. Create a Virtual Environment (recommended)

```bash
python -m venv venv
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate      # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Tesseract OCR (Required for scanned PDFs)

#### **Windows**

Download and install:
[https://github.com/tesseract-ocr/tesseract](https://github.com/tesseract-ocr/tesseract)

#### **Mac**

```bash
brew install tesseract
```

#### **Linux**

```bash
sudo apt install tesseract-ocr
```

---

# 🏃 **Running the Parser (CLI Mode)**

### Basic Usage:

```bash
python cc_parser.py path/to/statement.pdf
```

### Expected Output:

* Extracted card details
* Transaction list
* Fraud flags
* Spending analytics breakdown
* JSON-like formatted console output

---

# 📊 **Running the Dashboard (Interactive Mode)**

Just run:

```bash
streamlit run dashboard.py
```

Then your browser opens automatically.

### Dashboard Panels:

#### **1️⃣ Statement Summary**

* Card type (Visa/Mastercard/etc.)
* Bank (HDFC, SBI, ICICI, Axis, etc.)
* Statement period
* Total transactions & total spend

#### **2️⃣ Category Breakdown**

Pie chart of categorized spending.

#### **3️⃣ Monthly Trends**

Line or bar chart showing how you spend per category/month.

#### **4️⃣ Fraud Detection**

Flags transactions like:

* unusually large charges
* repeated merchant names same day
* duplicate amounts
* suspicious merchant keywords

#### **5️⃣ Historic Comparison** *(optional extension)*

---

# 🧠 **Inside `cc_parser.py` (Core Logic)**

### 🔎 1. PDF Extraction

```python
doc = fitz.open(pdf_path)
text = "\n".join(page.get_text() for page in doc)
```

### 📌 2. Heuristic Parsing

Regex to detect:

* card number prefix
* date range
* transaction rows (DATE | DESCRIPTION | AMOUNT)

### 📷 3. OCR fallback

```python
ocr_text = pytesseract.image_to_string(img)
```

### 🤖 4. LLM Fallback (simulated)

```python
llm_data = self._simulate_llm_fallback_extraction(raw_text)
```

### 📊 5. Analytics Engine

```python
data['analytics_breakdown'] = self._analyze_spending(transactions)
data['fraud_flags'] = self._flag_fraud(transactions)
```

---

# 🔮 **Future Enhancements**

| Feature                                      | Status      |
| -------------------------------------------- | ----------- |
| Multibank auto-template detection            | Planned     |
| Export to Excel/CSV                          | Coming soon |
| Real LLM API integration (OpenAI/Gemini)     | Optional    |
| Merchant category smart-classifier           | Planned     |
| Add billing vs payment reconciliation screen | Planned     |

---

# 🧪 **Sample Test PDFs**

To quickly demonstrate the dashboard, click:

> **Load Sample Analysis**

Inside the app.
This loads mock transactions without requiring PDFs.

---

# ⚠️ **Important Notes**

* This project **does not store or upload financial data**.
* Meant for **local demo use only**.
* LLM fallback is a **stub** to avoid API keys.

---

# 🤝 **Contributing**

Pull requests & feature suggestions are welcome!
You can open issues on GitHub if you'd like this expanded into a full fintech-grade parser.

---

# 📄 **License**

MIT License — free for personal and commercial use.

---

