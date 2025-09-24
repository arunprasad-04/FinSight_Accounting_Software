from flask import Flask, render_template, request, jsonify, Response
from flask_sqlalchemy import SQLAlchemy
import os
import requests
import json
import re
from datetime import datetime
import io
import csv
import google.generativeai as genai

app = Flask(__name__)
app.secret_key = 'your_super_secret_key'

# ----------------- API KEY CONFIGURATION -----------------
# IMPORTANT: You must add your two API keys in this section.

# 1. Google Gemini API Key (for the AI Q&A Dashboard)
# Get your key from: https://aistudio.google.com/
GEMINI_API_KEY = 'AIzaSyDHpgcElUYKGqXhgFEzRTn5xg4ZsKHbgVE' # <--- PASTE YOUR GEMINI KEY HERE
genai.configure(api_key=GEMINI_API_KEY)

# 2. OCR.space API Key (for reading receipt images)
# Get your key from: https://ocr.space/
OCR_API_KEY = 'K89201026088957' # <--- PASTE YOUR OCR.SPACE KEY HERE

# ----------------- DATABASE CONFIGURATION -----------------
project_dir = os.path.dirname(os.path.abspath(__file__))
database_file = f"sqlite:///{os.path.join(project_dir, 'finsight.db')}"
app.config['SQLALCHEMY_DATABASE_URI'] = database_file
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ----------------- DATABASE MODEL -----------------
class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    extracted_text = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.String(50), nullable=True)
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)
    

    def to_dict(self):
        return {
            'id': self.id,
            'category': self.category,
            'amount': self.amount,
            'date': self.transaction_date.strftime('%Y-%m-%d'),
            # Include full text for context if needed, but keep it simple for the AI
            'description': self.extracted_text[:100] + '...' if len(self.extracted_text) > 100 else self.extracted_text
        }
    
    def to_full_dict(self):
        """Returns all fields, used for the transaction list."""
        return {
            'id': self.id,
            'extracted_text': self.extracted_text,
            'category': self.category,
            'amount': self.amount,
            'date': self.transaction_date.strftime('%Y-%m-%d %H:%M:%S')
        }

# ----------------- UPLOAD CONFIGURATION -----------------
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ----------------- HELPER FUNCTIONS -----------------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def perform_ocr_from_bytes(file_bytes, filename):
    try:
        ocr_url = 'https://api.ocr.space/parse/image'
        response = requests.post(ocr_url, headers={'apikey': OCR_API_KEY}, files={filename: (filename, file_bytes)})
        response.raise_for_status()
        result = response.json()
        if result.get('IsErroredOnProcessing'):
            return f"OCR Error: {'; '.join(result.get('ErrorMessage', []))}", "ocr_error"
        if result.get('ParsedResults'):
            return result['ParsedResults'][0]['ParsedText'], None
        else:
            return "No text found by OCR.", "ocr_error"
    except Exception as e:
        return f"An unexpected error occurred during OCR: {e}", "general_error"

def categorize_text(text):
    text_lower = text.lower()
    if "starbucks" in text_lower or "coffee" in text_lower or "cafe" in text_lower:
        return "Food & Drinks"
    elif "supermarket" in text_lower or "groceries" in text_lower or "walmart" in text_lower:
        return "Groceries"
    elif "amazon" in text_lower:
        return "Shopping (Online)"
    elif "taxi" in text_lower or "uber" in text_lower or "lyft" in text_lower:
        return "Transportation"
    elif "home depot" in text_lower or "hardware" in text_lower:
        return "Hardware & Supplies"
    else:
        return "Uncategorized"

def extract_amount(text):
    text_lower = text.lower()
    total_match = re.search(r'(total|amount|due|balance)\s*[:]?\s*[\$£€]?\s*(\d+\.\d{2})', text_lower, re.IGNORECASE)
    if total_match:
        return total_match.group(2)
    matches = re.findall(r'(\d+\.\d{2})', text_lower)
    if matches:
        return f"{max([float(m) for m in matches]):.2f}"
    return "N/A"

def answer_query_with_gemini(question):
    transactions = Transaction.query.all()
    if not transactions:
        return "No transactions available. Please upload receipts."

    lines = [
        f"{tx.transaction_date.strftime('%Y-%m-%d')} | {tx.category} | ${tx.amount}"
        for tx in transactions
    ]
    context = "\n".join(lines)
    prompt = (
        f"You are FinSight AI. Here are the user's transactions:\n"
        f"{context}\n\n"
        f"User asks: \"{question}\"\n"
        f"Answer clearly using only these transactions."
    )

    try:
        import google.generativeai as genai
        response = genai.generate_text(
            model="models/text-bison-001",  # 👈 Replace this with EXACT output from test_models.py
            prompt=prompt
        )
        return response.generations[0].text
    except Exception as e:
        return f"⚠️ AI error: {e}"

# ----------------- FLASK ROUTES -----------------

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/transactions', methods=['GET'])
def get_transactions():
    transactions = Transaction.query.order_by(Transaction.transaction_date.desc()).all()
    return jsonify([tx.to_full_dict() for tx in transactions])

@app.route('/upload', methods=['POST'])
def upload_receipt():
    if 'file' not in request.files: return jsonify({'success': False, 'message': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '': return jsonify({'success': False, 'message': 'No selected file'}), 400
    if file and allowed_file(file.filename):
        filename = file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        with open(filepath, 'rb') as f: file_bytes = f.read()
        os.remove(filepath)
        extracted_text, ocr_error = perform_ocr_from_bytes(file_bytes, filename)
        if ocr_error: return jsonify({'success': False, 'message': extracted_text}), 500
        category = categorize_text(extracted_text)
        amount = extract_amount(extracted_text)
        new_transaction = Transaction(extracted_text=extracted_text, category=category, amount=amount)
        db.session.add(new_transaction)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Receipt processed successfully!', 'transaction': new_transaction.to_full_dict()})
    else: return jsonify({'success': False, 'message': 'File type not allowed'}), 400

@app.route('/delete/<int:transaction_id>', methods=['DELETE'])
def delete_transaction(transaction_id):
    tx = Transaction.query.get_or_404(transaction_id)
    db.session.delete(tx)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Transaction deleted.'})

@app.route('/update/<int:transaction_id>', methods=['POST'])
def update_transaction(transaction_id):
    tx = Transaction.query.get_or_404(transaction_id)
    data = request.json
    tx.category = data.get('category', tx.category)
    tx.amount = data.get('amount', tx.amount)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Transaction updated.', 'transaction': tx.to_full_dict()})
    
@app.route('/export/csv')
def export_csv():
    transactions = Transaction.query.all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Date', 'Category', 'Amount', 'Extracted Text'])
    for tx in transactions:
        writer.writerow([tx.id, tx.transaction_date.strftime('%Y-%m-%d'), tx.category, tx.amount, tx.extracted_text])
    output.seek(0)
    return Response(output, mimetype="text/csv", headers={"Content-Disposition": "attachment;filename=transactions.csv"})

@app.route('/query', methods=['POST'])
def handle_query():
    data = request.json
    question = data.get('question', '')
    answer = answer_query_with_gemini(question)
    return jsonify({'answer': answer})

# ----------------- APP STARTUP -----------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)