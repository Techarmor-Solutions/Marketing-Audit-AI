"""
keywords.py — Keyword research via DataForSEO API (with Google autocomplete fallback).

Usage:
  python3 keywords.py "project management software"
  python3 keywords.py "project management software" --location "United States"
  python3 keywords.py "project management software" --free  (Google autocomplete only)
"""
import sys
import json
import re
import base64
from datetime import datetime

try:
    import httpx
except ImportError:
    print(json.dumps({"error": "Run: pip3 install httpx"}))
    sys.exit(1)

# Import config (handles .env loading)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from config import DATAFORSEO_LOGIN, DATAFORSEO_PASSWORD, has_dataforseo


def get_auth_header() -> str:
    credentials = base64.b64encode(f"{DATAFORSEO_LOGIN}:{DATAFORSEO_PASSWORD}".encode()).decode()
    return f"Basic {credentials}"


def dataforseo_keyword_ideas(keyword: str, location: str = "United States", language: str = "en") -> dict:
    """Get keyword ideas with search volume from DataForSEO."""
    url = "https://api.dataforseo.com/v3/keywords_data/google_ads/keywords_for_keywords/live"

    payload = [{
        "keywords": [keyword],
        "location_name": location,
        "language_name": language,
        "include_serp_info": True,
        "include_adult_keywords": False,
    }]

    headers = {
        "Authorization": get_auth_header(),
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=30) as client:
            r = client.post(url, json=payload, headers=headers)
            data = r.json()

            if data.get("status_code") != 20000:
                return {"error": data.get("status_message", "DataForSEO error")}

            results = data.get("tasks", [{}])[0].get("result", [{}])[0].get("items", [])

            keywords = []
            for item in results[:50]:
                kw = {
                    "keyword": item.get("keyword", ""),
                    "search_volume": item.get("search_volume", 0),
                    "competition": item.get("competition", 0),
                    "competition_level": item.get("competition_level", ""),
                    "cpc": item.get("cpc", 0),
                }
                keywords.append(kw)

            # Sort by search volume
            keywords.sort(key=lambda x: x["search_volume"] or 0, reverse=True)
            return {"source": "dataforseo", "keywords": keywords}

    except Exception as e:
        return {"error": str(e)}


def dataforseo_keyword_difficulty(keywords: list, location: str = "United States") -> dict:
    """Get keyword difficulty scores."""
    url = "https://api.dataforseo.com/v3/dataforseo_labs/google/keyword_ideas/live"

    payload = [{
        "keywords": keywords[:10],
        "location_name": location,
        "language_name": "English",
        "include_serp_info": False,
    }]

    headers = {
        "Authorization": get_auth_header(),
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=30) as client:
            r = client.post(url, json=payload, headers=headers)
            data = r.json()

            if data.get("status_code") != 20000:
                return {}

            results = data.get("tasks", [{}])[0].get("result", [{}])[0].get("items", [])
            difficulties = {}
            for item in results:
                kw = item.get("keyword_info", {})
                kd = item.get("keyword_properties", {})
                keyword = item.get("keyword", "")
                if keyword:
                    difficulties[keyword] = {
                        "difficulty": kd.get("keyword_difficulty", 0),
                        "intent": kd.get("intent", ""),
                    }
            return difficulties
    except Exception:
        return {}


def google_autocomplete(keyword: str) -> list:
    """Free fallback: Google autocomplete suggestions."""
    suggestions = []

    # Google suggest API
    url = f"https://suggestqueries.google.com/complete/search?q={keyword}&client=firefox&hl=en"

    try:
        with httpx.Client(timeout=10, headers={"User-Agent": "Mozilla/5.0"}) as client:
            r = client.get(url)
            data = r.json()
            if len(data) > 1 and isinstance(data[1], list):
                suggestions.extend(data[1][:20])
    except Exception:
        pass

    # Also try alphabet expansion (seed + a, b, c...)
    url2 = f"https://suggestqueries.google.com/complete/search?q={keyword}+&client=firefox&hl=en"
    try:
        with httpx.Client(timeout=10, headers={"User-Agent": "Mozilla/5.0"}) as client:
            r = client.get(url2)
            data = r.json()
            if len(data) > 1 and isinstance(data[1], list):
                for s in data[1][:10]:
                    if s not in suggestions:
                        suggestions.append(s)
    except Exception:
        pass

    return [{"keyword": s, "search_volume": None, "source": "google_autocomplete"} for s in suggestions[:25]]


def research(keyword: str, location: str = "United States", free_only: bool = False) -> dict:
    result = {
        "seed_keyword": keyword,
        "location": location,
        "researched_at": datetime.utcnow().isoformat(),
    }

    if not free_only and has_dataforseo():
        kw_data = dataforseo_keyword_ideas(keyword, location)
        if "error" not in kw_data:
            result["source"] = "dataforseo"
            keywords = kw_data["keywords"]

            # Categorize by intent
            informational = [k for k in keywords if any(w in k["keyword"].lower() for w in ["how", "what", "why", "guide", "tutorial", "tips"])]
            commercial = [k for k in keywords if any(w in k["keyword"].lower() for w in ["best", "top", "review", "vs", "compare", "alternative"])]
            transactional = [k for k in keywords if any(w in k["keyword"].lower() for w in ["buy", "price", "cost", "cheap", "free", "download", "trial", "demo"])]

            # High-opportunity: high volume, lower competition
            opportunities = [k for k in keywords if (k["search_volume"] or 0) > 100 and k["competition_level"] in ("LOW", "MEDIUM", "")]
            opportunities.sort(key=lambda x: x["search_volume"] or 0, reverse=True)

            result["keywords"] = keywords[:30]
            result["insights"] = {
                "total_keywords_found": len(keywords),
                "informational_keywords": len(informational),
                "commercial_keywords": len(commercial),
                "transactional_keywords": len(transactional),
                "high_opportunity": opportunities[:10],
                "avg_cpc": round(sum(k["cpc"] or 0 for k in keywords) / max(1, len(keywords)), 2),
                "max_volume": max((k["search_volume"] or 0) for k in keywords) if keywords else 0,
            }
            return result

    # Fallback: Google autocomplete (free)
    result["source"] = "google_autocomplete_free"
    result["note"] = "No DataForSEO credentials. Add to config/.env for volume data. Showing Google suggestions."
    result["keywords"] = google_autocomplete(keyword)
    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 keywords.py \"keyword topic\" [--location \"United States\"] [--free]", file=sys.stderr)
        sys.exit(1)

    keyword = sys.argv[1]
    location = "United States"
    free_only = "--free" in sys.argv

    if "--location" in sys.argv:
        idx = sys.argv.index("--location")
        if idx + 1 < len(sys.argv):
            location = sys.argv[idx + 1]

    data = research(keyword, location, free_only)
    print(json.dumps(data, indent=2, default=str))
