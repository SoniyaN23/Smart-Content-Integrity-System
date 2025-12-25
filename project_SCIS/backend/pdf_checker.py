import pdfplumber
from difflib import SequenceMatcher
import os
import requests
import re

# Extract text from a PDF
def extract_text(pdf_path):
    try:
        with pdfplumber.open(pdf_path) as pdf:
            pages = [p.extract_text() or "" for p in pdf.pages]
            return "\n".join(pages)
    except Exception as e:
        print("PDF extract error:", e)
        return ""


# Sequence similarity
def ratio(a, b):
    return SequenceMatcher(None, a, b).ratio()


# Highlight copied fragments inside the sentence
def get_partial_highlight(main_sentence, compared_sentence, threshold=0.60):
    sm = SequenceMatcher(None, main_sentence, compared_sentence)
    highlighted = ""
    
    for opcode, a0, a1, b0, b1 in sm.get_opcodes():
        segment = main_sentence[a0:a1]

        if opcode in ("replace", "equal") and ratio(segment, compared_sentence[b0:b1]) >= threshold:
            highlighted += f"<mark style='background:#ffcccc'>{segment}</mark>"
        else:
            highlighted += segment

    return highlighted


# Google search API (optional)
def search_web_for_sentence(sentence, max_results=1):
    api_key = os.getenv("GOOGLE_API_KEY")
    cse_id = os.getenv("GOOGLE_CSE_ID")
    if not api_key or not cse_id:
        return []

    try:
        params = {
            "key": api_key,
            "cx": cse_id,
            "q": sentence,
            "num": max_results
        }
        resp = requests.get("https://www.googleapis.com/customsearch/v1", params=params, timeout=5)
        items = resp.json().get("items", []) or []
        return [i.get("link") for i in items if i.get("link")]
    except:
        return []


# Main Function
def compare_pdfs(main_pdf_path, other_pdf_paths):
    main_text = extract_text(main_pdf_path)
    results = []

    # Split into meaningful sentences
    main_sentences = [s.strip() for s in re.split(r"[.!?]", main_text) if len(s.split()) > 4]

    for path in other_pdf_paths:
        other_text = extract_text(path)
        other_sentences = [s.strip() for s in re.split(r"[.!?]", other_text) if len(s.split()) > 4]

        # Document similarity %
        similarity_score = ratio(main_text, other_text)
        similarity_score = round(similarity_score * 100, 2)

        partial_matches = []

        # Detect sentence-to-sentence plagiarism
        for ms in main_sentences:
            for osent in other_sentences:
                if ratio(ms, osent) >= 0.60:  # similarity threshold
                    highlighted = get_partial_highlight(ms, osent)
                    partial_matches.append(highlighted)
                    break

        # Remove duplicates
        partial_matches = list(dict.fromkeys(partial_matches))

        # Fetch web sources (max 3)
        web_sources = []
        for m in partial_matches[:3]:
            clean_m = re.sub("<.*?>", "", m)  # remove HTML tags for searching
            links = search_web_for_sentence(clean_m)
            for link in links:
                if link not in web_sources:
                    web_sources.append(link)

        results.append({
            "file": os.path.basename(path),
            "similarity": similarity_score,
            "matches": partial_matches,
            "sources": web_sources
        })

    return {
        "main_file": os.path.basename(main_pdf_path),
        "reports": results
    }
