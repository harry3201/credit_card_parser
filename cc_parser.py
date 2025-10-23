import os
import re
import json
import time
import requests
import fitz # PyMuPDF
import pytesseract
from PIL import Image
from io import BytesIO
from collections import defaultdict
from datetime import datetime

# --- CONFIGURATION & CONSTANTS ---
# Ensure Tesseract is installed and available in your system's PATH.
# If Tesseract is not in PATH, uncomment and set the path manually:
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Gemini API Configuration
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.5-flash-preview-09-2025"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"

# --- HELPER FUNCTIONS ---

def exponential_backoff_fetch(payload):
    """Handles API call with exponential backoff for resilience."""
    if not GEMINI_API_KEY:
        print("    [ERROR] GEMINI_API_KEY not set. Cannot use LLM fallback (Tier 3).")
        return None

    retries = 3
    base_delay = 2  # seconds

    for attempt in range(retries):
        try:
            headers = {'Content-Type': 'application/json'}
            # Increased timeout for complex LLM tasks (like PDF analysis)
            response = requests.post(API_URL, headers=headers, json=payload, timeout=45) 
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if attempt < retries - 1:
                delay = base_delay * (2 ** attempt)
                # print(f"    [WARN] API request failed (Attempt {attempt + 1}/{retries}). Retrying in {delay}s: {e}")
                time.sleep(delay)
            else:
                print(f"    [ERROR] Final API request failed after {retries} attempts: {e}")
                return None
    return None

def standardize_currency(amount_str):
    """Cleans and converts currency string to float, handling various formats."""
    if isinstance(amount_str, (int, float)):
        return amount_str
    if amount_str is None or str(amount_str).strip().lower() in ["n/a", ""]:
        return 0.0
    
    # Remove currency symbols, thousands separators (commas), and strip whitespace
    cleaned = re.sub(r'[$,]', '', str(amount_str).strip())
    
    # Handle common negative formats (e.g., (12.34))
    if cleaned.startswith('(') and cleaned.endswith(')'):
        cleaned = '-' + cleaned[1:-1]
        
    try:
        return float(cleaned)
    except ValueError:
        return 0.0

# --- CORE PARSER CLASS ---

class StatementParser:
    def __init__(self, tesseract_cmd=None):
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        
        # Keywords for Smart Spending Analytics
        self.category_keywords = {
            "Travel": ["airline", "hotel", "uber", "lyft", "southwest", "delta", "booking.com"],
            "Dining": ["restaurant", "cafe", "diner", "starbucks", "doordash", "ubereats", "pizza"],
            "Groceries": ["kroger", "safeway", "whole foods", "aldi", "sprouts", "market", "food store"],
            "Shopping": ["amazon", "best buy", "walmart", "target", "nike", "ebay"],
            "Utilities": ["electric", "water", "gas co", "internet", "phone bill", "verizon"],
            "Subscription": ["netflix", "spotify", "hulu", "apple pay sub", "patreon", "subscription"],
            "Payment/Credit": ["payment", "credit", "refund", "return"],
            "ATM/Cash": ["atm withdrawal", "cash advance"],
            "Other": []
        }
        
        # Default structure ensures all fields are present even if empty
        self.default_data_structure = {
            "account_holder": "N/A",
            "card_variant": "N/A",
            "last_four": "N/A",
            "statement_date": "N/A",
            "statement_period": "N/A",
            "due_date": "N/A",
            "total_balance": "N/A",
            "minimum_payment": "N/A",
            "previous_balance": "N/A",
            "transactions": [],
            "analytics_breakdown": {},
            "fraud_flags": []
        }

    # --- EXTRACTION TIER 1/2: Text and OCR ---

    def _extract_text_and_ocr(self, pdf_path, use_ocr=False):
        """Tier 1/2: Extracts text from PDF using PyMuPDF or OCR."""
        doc = None
        full_text = ""
        try:
            doc = fitz.open(pdf_path)
        except Exception as e:
            print(f"[ERROR] Could not open PDF file: {e}")
            return None

        if use_ocr:
            print(f"    [INFO] Executing OCR (Tier 2 Fallback) for {pdf_path}...")
            # Use a higher DPI (300) for better OCR accuracy
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72, 300 / 72))
                img = Image.open(BytesIO(pix.tobytes("ppm")))
                full_text += pytesseract.image_to_string(img) + "\n--PAGE BREAK--\n"
        else:
            # Tier 1 Primary (Digital Text)
            for page in doc:
                full_text += page.get_text("text") + "\n--PAGE BREAK--\n"

        doc.close()
        return full_text.strip()

    # --- EXTRACTION TIER 1/2: Regex/Heuristics ---

    def _extract_heuristic(self, text):
        """Tier 1/2 Post-Processing: Uses Regex and heuristics."""
        data = self.default_data_structure.copy()
        
        # Regular Expressions (Designed to be flexible across issuers)
        CURRENCY_RE = r'(\$?\s*[\d,]+\.\d{2})'
        DATE_RE = r'(\d{1,2}/\d{1,2}/\d{2,4}|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{2,4})'

        # 1. Financial Summary
        data['total_balance'] = self._search_and_clean(text, r'(?:TOTAL BALANCE DUE|New Balance|Current Balance|AMOUNT DUE)\s*[:-]?\s*' + CURRENCY_RE)
        data['minimum_payment'] = self._search_and_clean(text, r'(?:Minimum Payment Due|Min\. Due)\s*[:-]?\s*' + CURRENCY_RE)
        data['previous_balance'] = self._search_and_clean(text, r'(?:Previous Balance|Outstanding Balance|Starting Balance)\s*[:-]?\s*' + CURRENCY_RE)

        # 2. Card/Billing Cycle Details
        data['due_date'] = self._search_and_clean(text, r'(?:Due Date|Payment Due|PAYMENT DUE DATE):\s*?' + DATE_RE)
        data['statement_date'] = self._search_and_clean(text, r'(?:Statement Date|STATEMENT CLOSING DATE|Billing Date):\s*?' + DATE_RE)
        data['last_four'] = self._search_and_clean(text, r'(?:Card Number|Account Number ending in)\s*[:-]?\s*\**(\d{4})')
        data['card_variant'] = self._search_and_clean(text, r'(?:Card Type|Card Variant|Card Name):\s*?([\w\s-]+)')

        # 3. Account Holder Name (Simple heuristic)
        name_match = re.search(r'\b(?:Mr|Ms|Dr|Mrs)\.\s*([A-Za-z]+(?:\s+[A-Za-z]+){1,3})\b', text)
        if name_match: 
            data['account_holder'] = name_match.group(1).strip()

        # 4. Simple Transaction Extraction (Unreliable but necessary fallback)
        tx_lines = []
        # Pattern: Date (2-3 words) Merchant Description Amount
        tx_pattern = r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*)\s+(.*?)\s+(%s)' % CURRENCY_RE
        
        tx_start = re.search(r'(?:TRANSACTIONS|DETAILS OF TRANSACTIONS|PURCHASES AND PAYMENTS)', text, re.IGNORECASE)
        if tx_start:
            tx_block = text[tx_start.end():]
            for match in re.finditer(tx_pattern, tx_block, re.IGNORECASE):
                # We assume heuristic amounts are purchases for now
                amount = standardize_currency(match.group(3).strip())
                if amount != 0.0: 
                    tx_lines.append({
                        "date": match.group(1).strip(),
                        "description": match.group(2).strip(),
                        "amount": amount
                    })
            data['transactions'] = tx_lines

        return data

    def _search_and_clean(self, text, regex):
        """Helper to search and return clean value, or N/A."""
        match = re.search(regex, text, re.IGNORECASE | re.MULTILINE)
        if match:
            # If the regex has a capture group (other than 0), return that
            if len(match.groups()) > 0:
                return match.group(1).strip()
            return match.group(0).strip()
        return "N/A"

    # --- EXTRACTION TIER 3: LLM Fallback ---

    def _llm_fallback_extraction(self, text):
        """Tier 3: Uses Gemini API for reliable, structured data extraction."""
        print("    [INFO] Executing LLM Fallback (Tier 3)...")

        # Define the expanded JSON schema for extraction
        response_schema = {
            "type": "OBJECT",
            "properties": {
                "account_holder": {"type": "STRING", "description": "The name of the account holder."},
                "card_variant": {"type": "STRING", "description": "The type of card, e.g., 'Visa Signature', 'Amex Gold'."},
                "last_four": {"type": "STRING", "description": "The last 4 digits of the card or account number."},
                "statement_date": {"type": "STRING", "description": "The closing date of the statement."},
                "statement_period": {"type": "STRING", "description": "The full period covered, e.g., 'Oct 15 - Nov 14, 2024'."},
                "due_date": {"type": "STRING", "description": "The payment due date."},
                "total_balance": {"type": "STRING", "description": "The total amount due."},
                "minimum_payment": {"type": "STRING", "description": "The minimum payment amount."},
                "previous_balance": {"type": "STRING", "description": "The previous statement's closing balance."},
                "transactions": {
                    "type": "ARRAY",
                    "description": "A list of all transactions (purchases, payments, refunds). Capture up to 20.",
                    "items": {
                        "type": "OBJECT",
                        "properties": {
                            "date": {"type": "STRING", "description": "Transaction date."},
                            "description": {"type": "STRING", "description": "Merchant name or transaction description."},
                            "amount": {"type": "STRING", "description": "Transaction amount. POSITIVE for purchase/debit, NEGATIVE for payment/credit."}
                        },
                    }
                }
            },
            "required": ["total_balance", "due_date", "transactions"]
        }

        system_prompt = (
            "You are an expert financial document parser. Extract all requested fields from the credit card statement text. "
            "Output the results ONLY as a JSON object strictly following the provided schema. "
            "Convert all monetary values to simple numerical strings (e.g., 1250.75 or -50.00). "
            "If a field is not found, use 'N/A'. The text is raw and may contain noise."
        )

        user_query = f"Analyze the full text of this credit card statement and extract the structured data:\n\n---\n{text}"

        payload = {
            "contents": [{ "parts": [{ "text": user_query }] }],
            "systemInstruction": { "parts": [{ "text": system_prompt }] },
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": response_schema
            }
        }

        try:
            response_json = exponential_backoff_fetch(payload)
            if not response_json: return None
            
            # Extract JSON string from the response structure
            json_string = response_json.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '{}')
            parsed_data = json.loads(json_string)
            print("    [INFO] LLM extraction successful.")
            
            # Clean up amounts after LLM extraction
            for tx in parsed_data.get('transactions', []):
                tx['amount'] = standardize_currency(tx.get('amount'))
                
            return parsed_data
            
        except (json.JSONDecodeError, KeyError) as e:
            print(f"    [ERROR] LLM returned invalid or incomplete data: {e}")
            return None
        except Exception as e:
            print(f"    [ERROR] Error during LLM processing: {e}")
            return None

    # --- ANALYTICS AND FRAUD DETECTION ---

    def _categorize_transaction(self, description):
        """Smart Spending Analytics: Assigns a category based on keywords."""
        description = description.lower()
        for category, keywords in self.category_keywords.items():
            if category not in ["Payment/Credit", "Other"] and any(k in description for k in keywords):
                return category
        
        # Check for payments/credits last
        if any(k in description for k in self.category_keywords["Payment/Credit"]):
             return "Payment/Credit"
        
        return "Other"

    def _analyze_spending(self, transactions):
        """Calculates category breakdown and identifies spending trends."""
        breakdown = defaultdict(lambda: {'total': 0.0, 'count': 0})
        total_spending = 0.0
        
        for tx in transactions:
            amount = tx.get('amount', 0.0)
            category = self._categorize_transaction(tx.get('description', ''))
            tx['category'] = category # Add category back to transaction list

            if amount > 0 and category not in ["Payment/Credit"]: # Only analyze purchases/debits
                total_spending += amount
                breakdown[category]['total'] += amount
                breakdown[category]['count'] += 1

        # Convert to final list format for JSON/UI consumption
        result = []
        for category, data in breakdown.items():
            result.append({
                "category": category,
                "total_spent": round(data['total'], 2),
                "transaction_count": data['count'],
                "percentage": round((data['total'] / total_spending) * 100, 2) if total_spending else 0.0
            })
        
        return result

    def _flag_fraud(self, transactions):
        """Heuristic Fraud Detection (Unique Functionality)."""
        flags = []
        high_value_threshold = 750.00
        international_tx_count = 0
        
        # Heuristic 1: High single transaction amount
        for tx in transactions:
            amount = tx.get('amount', 0.0)
            description = tx.get('description', 'N/A')
            
            if amount > high_value_threshold:
                flags.append(f"🚩 High Value Transaction: ${amount:.2f} at {description}")
            
            # Heuristic 2: International/Suspicious Keywords
            if "fx" in description.lower() or "foreign transaction" in description.lower():
                international_tx_count += 1

        if international_tx_count >= 2:
            flags.append(f"⚠️ Multiple International Transactions ({international_tx_count} detected). Review activity.")
        
        # Heuristic 3: ATM/Cash Advance warning
        if any(tx['category'] == "ATM/Cash" for tx in transactions):
             flags.append(f"🚨 Cash Advance/ATM Withdrawal detected. Check associated fees.")

        return flags

    # --- MAIN PUBLIC METHOD ---

    def parse_statement(self, pdf_path, use_ocr=False):
        """Main method to parse a single statement and run analytics."""
        
        print(f"    [TASK] Extracting text from {pdf_path}")
        raw_text = self._extract_text_and_ocr(pdf_path, use_ocr=use_ocr)
        if not raw_text:
            return {"file": pdf_path, "status": "Failed: Text extraction failed"}
        
        # 1. Attempt heuristic extraction (Tier 1/2)
        data = self._extract_heuristic(raw_text)
        extraction_source = "Heuristic/Regex"
        
        # 2. Check for critical missing data points (Total Balance, Due Date)
        if data['total_balance'] == 'N/A' or data['due_date'] == 'N/A' or len(data['transactions']) < 3:
            # 3. Fallback to LLM (Tier 3)
            llm_data = self._llm_fallback_extraction(raw_text)
            
            if llm_data:
                # Merge heuristic data with LLM data (LLM data takes priority)
                data.update({k: v for k, v in llm_data.items() if v not in ["N/A", "", None]})
                extraction_source = "LLM Fallback"
            else:
                print(f"    [WARN] LLM Fallback failed for {pdf_path}. Using partial heuristic data.")

        # 4. Process Analytics (Categorization and Fraud Detection)
        transactions = data.get('transactions', [])
        data['analytics_breakdown'] = self._analyze_spending(transactions)
        data['fraud_flags'] = self._flag_fraud(transactions)
        data['transactions'] = transactions # Now contains the added 'category' field
        
        return {
            "file": pdf_path,
            "status": "Success",
            "source": extraction_source,
            "data": data
        }

    # --- EXPORT METHOD ---

    def export_data(self, data, format_type):
        """Handles JSON, CSV, and simulated Excel export."""
        if not isinstance(data, list):
            data = [data]
            
        output_data = []
        for result in data:
            if result['status'] == 'Success':
                # Flatten the structure for easier export
                flat_data = {
                    "file_name": result['file'],
                    "source": result['source'],
                    **{k: v for k, v in result['data'].items() if k not in ['transactions', 'analytics_breakdown', 'fraud_flags']},
                    "transaction_count": len(result['data']['transactions']),
                    "categories_detected": ", ".join([f"{b['category']} (${b['total_spent']:.2f})" for b in result['data']['analytics_breakdown']]),
                    "fraud_flags": "; ".join(result['data']['fraud_flags']),
                }
                output_data.append(flat_data)

        if format_type.lower() == 'json':
            # This is the full, structured output used by the dashboard
            return json.dumps(data, indent=4)
        
        elif format_type.lower() == 'csv':
            # Simplified CSV generation simulation
            import csv
            from io import StringIO
            
            output = StringIO()
            fieldnames = output_data[0].keys() if output_data else []
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(output_data)
            print(f"\n[INFO] Generated CSV output for {len(output_data)} statements.")
            return output.getvalue()
            
        elif format_type.lower() == 'excel':
            # Placeholder for Excel/Chart generation libraries like pandas/openpyxl
            print(f"\n[INFO] Excel/Chart generation simulated. Data successfully prepared for Pandas/OpenPyXL export.")
            return f"Excel data prepared successfully for {len(output_data)} statements."
            
        return "Unknown export format."

# --- MAIN EXECUTION ---

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Credit Card Statement Parser with Advanced Features.")
    parser.add_argument("pdf_paths", nargs='+', help="One or more paths to the PDF credit card statements (Batch Processing).")
    parser.add_argument("--ocr", action="store_true", help="Force OCR mode (Tier 2) for all scanned PDFs.")
    parser.add_argument("--export", default="json", choices=['json', 'csv', 'excel'], help="Specify the export format (json, csv, excel).")
    
    args = parser.parse_args()
    
    parser_instance = StatementParser()
    all_results = []
    
    print("="*60)
    print("🚀 Starting Credit Card Statement Batch Parser")
    print("="*60)

    for i, pdf_path in enumerate(args.pdf_paths):
        print(f"\nProcessing File {i+1}/{len(args.pdf_paths)}: {pdf_path}")
        if not os.path.exists(pdf_path):
            print(f"    [FATAL] File not found: {pdf_path}. Skipping.")
            continue
            
        result = parser_instance.parse_statement(pdf_path, use_ocr=args.ocr)
        all_results.append(result)
        
        # Display summary after each file
        print("-" * 40)
        print(f"| Status: {result['status']:<15} | Source: {result.get('source', 'N/A')}")
        print("-" * 40)

    # Final Export
    print("\n" + "="*60)
    export_output = parser_instance.export_data(all_results, args.export)
    print("="*60)
    
    if args.export.lower() == 'json' or args.export.lower() == 'csv':
        print(f"\n--- {args.export.upper()} OUTPUT ---")
        print(export_output)
