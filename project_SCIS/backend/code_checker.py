import re
import ast
import os
import requests
from difflib import SequenceMatcher
from dotenv import load_dotenv
load_dotenv()
GITHUB_API_KEY = os.getenv("GITHUB_API_KEY")

if not GITHUB_API_KEY:
    print("WARNING: GITHUB_API_KEY not found in .env file!")


def normalize_code(code):
    code = re.sub(r'//.*?$|/\*.*?\*/|#.*?$', '', code,
                  flags=re.MULTILINE | re.DOTALL)
    code = re.sub(r'\s+', ' ', code)
    return code.strip()

def token_similarity(c1, c2):
    return SequenceMatcher(None, c1, c2).ratio()


def extract_blocks(code, size=5):
    lines = code.split("\n")
    blocks = []

    for i in range(len(lines) - size + 1):
        block = "\n".join(lines[i:i+size]).strip()
        if len(block) > 20:
            blocks.append(block)

    return blocks


def extract_fingerprint_lines(code):
    lines = code.split("\n")
    result = []

    for l in lines:
        l = l.strip()
        if len(l) > 10 and "(" in l and not l.startswith("#"):
            result.append(l)

    return result[:5] 

def github_search_code(query):
    headers = {
        "Authorization": f"token {GITHUB_API_KEY}",
        "Accept": "application/vnd.github.v3+json"
    }

    url = "https://api.github.com/search/code"
    params = {"q": query}

    try:
        res = requests.get(url, headers=headers, params=params, timeout=8)
        data = res.json()

        links = []
        for item in data.get("items", []):
            links.append(item.get("html_url"))

        return links[:5]  

    except Exception as e:
        print("GitHub API Error:", e)
        return []


def fetch_raw_github(url):
    try:
        raw_url = (
            url.replace("github.com", "raw.githubusercontent.com")
            .replace("/blob/", "/")
        )
        res = requests.get(raw_url, timeout=8)
        return res.text
    except:
        return ""


def analyze_code(code):

    raw_input = code
    clean_input = normalize_code(code)

    blocks = extract_blocks(raw_input)
    fingerprints = extract_fingerprint_lines(raw_input)

    matched_blocks = []
    all_links = []
    highest_similarity = 0

    for fp in fingerprints:
        github_results = github_search_code(fp)

        for link in github_results:
            all_links.append(link)

            gh_raw = fetch_raw_github(link)
            gh_clean = normalize_code(gh_raw)

            sim = token_similarity(clean_input, gh_clean)

            if sim > highest_similarity:
                highest_similarity = sim

    for block in blocks:
        sim = token_similarity(clean_input, block)
        if sim > 0.55:
            matched_blocks.append(
                f"<mark style='background:#ffcccc'>{block}</mark>"
            )

    similarity_percent = round(highest_similarity * 100, 2)

    return {
        "similarity": similarity_percent,
        "github_sources": list(dict.fromkeys(all_links)),
        "matched_blocks": matched_blocks
    }
