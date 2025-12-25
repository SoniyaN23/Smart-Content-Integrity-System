import os
import re
import math
import requests
from difflib import SequenceMatcher

GOOGLE_SEARCH_API_KEY = os.getenv("GOOGLE_SEARCH_API_KEY")
GOOGLE_SEARCH_ENGINE_ID = os.getenv("GOOGLE_SEARCH_ENGINE_ID")

MAX_TEXT_FOR_AI = 500
MAX_TEXT_FOR_QUERY = 200



def _clean(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()



def fetch_web_matches(user_text: str, max_results: int = 5):
    results = []

    if not GOOGLE_SEARCH_API_KEY or not GOOGLE_SEARCH_ENGINE_ID:
        print("DEBUG: Missing Google Search API configuration.")
        return results

    query = user_text[:MAX_TEXT_FOR_QUERY]

    params = {
        "key": GOOGLE_SEARCH_API_KEY,
        "cx": GOOGLE_SEARCH_ENGINE_ID,
        "q": query,
        "num": max_results,
    }

    try:
        r = requests.get("https://www.googleapis.com/customsearch/v1", params=params, timeout=10)
        r.raise_for_status()
        data = r.json()

        for item in data.get("items", []):
            results.append({
                "url": item.get("link", ""),
                "title": item.get("title", ""),
                "snippet": item.get("snippet", "") or "",
            })

    except Exception as e:
        print("DEBUG: Google Search error:", e)

    return results



def sentence_perplexity(text):
    """
    Simple perplexity estimate using word frequency.
    AI text → more repetitive → lower perplexity
    Human text → more diverse → higher perplexity
    """
    words = re.findall(r'\w+', text.lower())
    if len(words) < 5:
        return 50  

    freq = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1

    probs = [freq[w] / len(words) for w in words]
    entropy = -sum(p * math.log2(p) for p in probs)
    perplexity = math.pow(2, entropy)

    return perplexity


def detect_ai_content(text: str):
    """
    Lightweight AI detection based on perplexity.
    """
    text = text[:MAX_TEXT_FOR_AI]

    perplexity = sentence_perplexity(text)
    print("DEBUG — Perplexity:", perplexity)

    if perplexity < 5:
        ai_score = 90
    elif perplexity < 10:
        ai_score = 75
    elif perplexity < 20:
        ai_score = 50
    elif perplexity < 35:
        ai_score = 30
    else:
        ai_score = 10

    ai_score = max(1, min(ai_score, 99))
    human_score = 100 - ai_score

    return round(ai_score, 2), round(human_score, 2)


def compute_similarity(user_text: str, web_results):
    user_clean = _clean(user_text)
    if not user_clean:
        return 0

    if web_results:
        best = 0.0
        for item in web_results:
            t = _clean(item.get("snippet", "") + " " + item.get("title", ""))
            if not t:
                continue
            score = SequenceMatcher(None, user_clean, t).ratio()
            best = max(best, score)
        return round(best * 100, 2)

    words = user_clean.split()
    if len(words) < 12:
        return 0

    repeated = len(words) - len(set(words))
    similarity = (repeated / len(words)) * 100
    return round(min(similarity, 98), 2)



def build_suggestions(user_text: str, web_results, similarity):
    if similarity == 0:
        return [
            "No matching sources found. Your content seems original.",
            "Still, ensure you cite references for factual statements."
        ]

    return [
        "Some parts of your writing resemble online sources.",
        "Consider paraphrasing or citing the content properly."
    ]


def analyze_text(user_text: str, max_web_results=5):
    if not user_text.strip():
        return {
            "similarity": 0,
            "ai_score": 0,
            "human_score": 100,
            "sources": [],
            "snippets": [],
            "suggestions": ["No text provided."]
        }

    web_results = fetch_web_matches(user_text, max_web_results)

    similarity = compute_similarity(user_text, web_results)

    ai_score, human_score = detect_ai_content(user_text)

    sources = []
    snippets = []
    for item in web_results:
        sources.append({
            "url": item.get("url", ""),
            "title": item.get("title", ""),
            "excerpt": item.get("snippet", "")
        })
        snippets.append({
            "text": item.get("snippet", ""),
            "source": item.get("url", "")
        })
    suggestions = build_suggestions(user_text, web_results, similarity)

    return {
        "similarity": float(similarity),
        "ai_score": float(ai_score),
        "human_score": float(human_score),
        "sources": sources,
        "snippets": snippets,
        "suggestions": suggestions,
    }