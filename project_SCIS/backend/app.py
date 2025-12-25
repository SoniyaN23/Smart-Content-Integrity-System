from flask import Flask, request, jsonify, render_template, send_from_directory, send_file
from flask_cors import CORS
import os
import json

from text_similarity import analyze_text
from pdf_checker import compare_pdfs
from code_checker import analyze_code

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/text_check.html")
def text_page():
    return render_template("text_check.html")


@app.route("/pdf_compare.html")
def pdf_page():
    return render_template("pdf_compare.html")


@app.route("/code_check.html")
def code_page():
    return render_template("code_check.html")


@app.route("/result.html")
def result_page():
    return render_template("result.html")


@app.route("/result_pdf.html")
def pdf_result_page():
    return render_template("result_pdf.html")

@app.route("/result_code.html")
def code_result_page():
    return render_template("result_code.html")

@app.route("/api/check_text", methods=["POST"])
def api_check_text():
    text = ""

    if request.is_json:
        data = request.get_json(silent=True) or {}
        text = (data.get("text") or "").strip()

    if not text and "text" in request.form:
        text = request.form.get("text", "").strip()

    if "file" in request.files:
        file = request.files["file"]
        if file.filename.endswith(".txt"):
            text = file.read().decode("utf-8", errors="ignore")
        elif file.filename.endswith(".pdf"):
            try:
                import pdfplumber
                with pdfplumber.open(file) as pdf:
                    pages = [p.extract_text() or "" for p in pdf.pages]
                    text = "\n".join(pages)
            except Exception as e:
                print("PDF extraction error:", e)

    if not text:
        return jsonify({"error": "No text provided"}), 400

    result = analyze_text(text)
    return jsonify(result)


@app.route("/api/check_pdf", methods=["POST"])
def api_check_pdf():
    if "main_pdf" not in request.files or "pdf_files" not in request.files:
        return jsonify({"error": "Upload PDF files"}), 400

    main_pdf = request.files["main_pdf"]
    other_pdfs = request.files.getlist("pdf_files")

    main_path = os.path.join(UPLOAD_FOLDER, "main.pdf")
    main_pdf.save(main_path)

    other_paths = []
    for i, pdf in enumerate(other_pdfs):
        p = os.path.join(UPLOAD_FOLDER, f"other_{i}.pdf")
        pdf.save(p)
        other_paths.append(p)

    result = compare_pdfs(main_path, other_paths)

    formatted = {"results": []}
    for r in result["reports"]:
        formatted["results"].append({
            "filename": r["file"],
            "similarity": r["similarity"],
            "matches": r.get("matches", []),
            "sources": r.get("sources", [])
        })

    json_path = os.path.join(UPLOAD_FOLDER, "last_pdf_result.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(formatted, f, ensure_ascii=False, indent=2)

    return jsonify(formatted)

@app.route("/api/download_pdf_report")
def download_pdf_report():
    json_path = os.path.join(UPLOAD_FOLDER, "last_pdf_result.json")
    if not os.path.exists(json_path):
        return "No report data found.", 400

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    report_path = os.path.join(UPLOAD_FOLDER, "pdf_report.pdf")
    c = canvas.Canvas(report_path, pagesize=A4)
    width, height = A4
    y = height - 2 * cm

    c.setFont("Helvetica-Bold", 16)
    c.drawString(2 * cm, y, "Smart Content Integrity — PDF Similarity Report")
    y -= 1 * cm

    c.setFont("Helvetica", 11)
    c.drawString(2 * cm, y, "Generated report for latest PDF comparison.")
    y -= 0.8 * cm

    for item in data.get("results", []):
        if y < 3 * cm:
            c.showPage()
            y = height - 2 * cm

        c.setFont("Helvetica-Bold", 12)
        c.drawString(2 * cm, y, f"File: {item['filename']} | Similarity: {item['similarity']}%")
        y -= 0.6 * cm

        c.setFont("Helvetica-Oblique", 10)
        c.drawString(2 * cm, y, "Matching Web Sources:")
        y -= 0.5 * cm

        sources = item.get("sources", [])
        if not sources:
            c.drawString(2.3 * cm, y, "No matching web sources detected.")
            y -= 0.7 * cm
        else:
            for s in sources:
                text = (s[:95] + "...") if len(s) > 95 else s
                c.drawString(2.3 * cm, y, f"- {text}")
                y -= 0.4 * cm

        matches = item.get("matches", [])
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(2 * cm, y, "Matched Sentences:")
        y -= 0.5 * cm

        if not matches:
            c.drawString(2.3 * cm, y, "No matching sentences detected.")
            y -= 0.7 * cm
        else:
            c.setFont("Helvetica", 10)
            for line in matches:
                while len(line) > 0:
                    segment = line[:100]
                    line = line[100:]
                    c.drawString(2.3 * cm, y, segment)
                    y -= 0.4 * cm

    c.save()
    return send_file(report_path, as_attachment=True, download_name="pdf_similarity_report.pdf")


@app.route("/api/check_code", methods=["POST"])
def api_check_code():
    code = ""

    if request.is_json:
        code = request.json.get("code", "")

    if not code and "code" in request.form:
        code = request.form.get("code", "")

    if not code and "file" in request.files:
        code = request.files["file"].read().decode("utf-8", errors="ignore")

    if not code:
        return jsonify({"error": "No code provided"}), 400

    result = analyze_code(code)
    return jsonify(result)

@app.route('/static/<path:path>')
def send_static(path):
    return send_from_directory('static', path)

if __name__ == "__main__":
    print(" Flask Backend Running on http://127.0.0.1:5000")
    app.run(debug=True)
