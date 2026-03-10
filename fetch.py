"""
fetch.py — Fetch a URL and parse its HTML into compact JSON for AI analysis.

Outputs a JSON summary with ~2-5K tokens (vs 50-200K for raw HTML).

Usage:
  python3 fetch.py https://example.com
  python3 fetch.py https://example.com --full  (include more detail)
"""
import sys
import json
import re
import ssl
import socket
from urllib.parse import urlparse, urljoin
from datetime import datetime

try:
    import httpx
    from bs4 import BeautifulSoup
except ImportError:
    print(json.dumps({"error": "Missing dependencies. Run: pip3 install httpx beautifulsoup4"}))
    sys.exit(1)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

TRACKING_PATTERNS = {
    "Google Analytics": ["google-analytics.com", "googletagmanager.com", "gtag(", "ga("],
    "Meta Pixel": ["connect.facebook.net", "fbq(", "facebook-jssdk"],
    "HubSpot": ["hs-scripts.com", "hubspot.com"],
    "Intercom": ["intercom.io", "intercomSettings"],
    "Hotjar": ["hotjar.com", "hj("],
    "Mixpanel": ["mixpanel.com"],
    "Segment": ["segment.com", "analytics.js"],
    "LinkedIn Insight": ["snap.licdn.com"],
    "Drift": ["drift.com"],
    "Crisp": ["crisp.chat"],
}

CTA_KEYWORDS = [
    "get started", "sign up", "start free", "try free", "start trial", "free trial",
    "book demo", "request demo", "schedule demo", "watch demo", "see demo",
    "buy now", "shop now", "add to cart", "checkout",
    "download", "get the guide", "get ebook", "get whitepaper",
    "contact us", "talk to sales", "speak to an expert",
    "learn more", "see pricing", "view pricing", "get pricing",
    "join", "subscribe", "get access", "claim your spot",
]


def check_ssl(hostname: str) -> dict:
    try:
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(socket.socket(), server_hostname=hostname) as s:
            s.settimeout(5)
            s.connect((hostname, 443))
            cert = s.getpeercert()
            expire = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
            days_left = (expire - datetime.utcnow()).days
            return {"valid": True, "expires_days": days_left, "issuer": cert.get("issuer", [{}])[-1] if cert.get("issuer") else "unknown"}
    except Exception as e:
        return {"valid": False, "error": str(e)}


def detect_tracking(html: str) -> list:
    detected = []
    html_lower = html.lower()
    for tool, patterns in TRACKING_PATTERNS.items():
        if any(p.lower() in html_lower for p in patterns):
            detected.append(tool)
    return detected


def extract_ctas(soup) -> list:
    ctas = []
    seen = set()

    # Buttons
    for el in soup.find_all(["button", "a", "input"]):
        text = ""
        if el.name == "input" and el.get("type") in ("submit", "button"):
            text = el.get("value", "")
        else:
            text = el.get_text(strip=True)

        if not text or len(text) < 2 or len(text) > 80:
            continue

        text_lower = text.lower()
        is_cta = any(kw in text_lower for kw in CTA_KEYWORDS)

        if is_cta and text not in seen:
            seen.add(text)
            href = el.get("href", "")
            ctas.append({"text": text, "href": href[:100] if href else ""})

    return ctas[:20]


def extract_schema(soup) -> list:
    schemas = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string)
            if isinstance(data, dict):
                schemas.append({"type": data.get("@type", "Unknown")})
            elif isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        schemas.append({"type": item.get("@type", "Unknown")})
        except Exception:
            pass
    return schemas


def extract_social_proof(soup) -> dict:
    text = soup.get_text(" ", strip=True).lower()

    # Testimonial indicators
    testimonial_count = len(soup.find_all(class_=re.compile(r"testimonial|review|quote|customer", re.I)))
    has_ratings = bool(re.search(r'\d+\.?\d*\s*(?:stars?|out of 5|/5)', text))
    has_logos = len(soup.find_all(class_=re.compile(r"logo|brand|partner|client", re.I)))

    # Numbers (social proof stats)
    stats = re.findall(r'[\d,]+\+?\s*(?:customers?|users?|companies?|businesses?|teams?|clients?)', text)

    return {
        "testimonial_elements": testimonial_count,
        "has_star_ratings": has_ratings,
        "logo_elements": min(has_logos, 20),
        "social_stats": stats[:5],
    }


def fetch_url(url: str, full: bool = False) -> dict:
    parsed = urlparse(url)
    if not parsed.scheme:
        url = "https://" + url
        parsed = urlparse(url)

    hostname = parsed.netloc

    result = {
        "url": url,
        "hostname": hostname,
        "fetched_at": datetime.utcnow().isoformat(),
    }

    try:
        with httpx.Client(headers=HEADERS, timeout=20, follow_redirects=True) as client:
            resp = client.get(url)
            result["status_code"] = resp.status_code
            result["final_url"] = str(resp.url)
            result["content_type"] = resp.headers.get("content-type", "")

            html = resp.text
            soup = BeautifulSoup(html, "lxml")

            # Remove scripts and styles for text extraction
            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()

            # === SEO Metadata ===
            title = soup.find("title")
            meta_desc = soup.find("meta", attrs={"name": "description"})
            meta_robots = soup.find("meta", attrs={"name": "robots"})
            canonical = soup.find("link", attrs={"rel": "canonical"})
            og_title = soup.find("meta", property="og:title")
            og_desc = soup.find("meta", property="og:description")
            og_image = soup.find("meta", property="og:image")

            result["seo"] = {
                "title": title.get_text(strip=True) if title else "",
                "title_length": len(title.get_text(strip=True)) if title else 0,
                "meta_description": meta_desc.get("content", "") if meta_desc else "",
                "meta_description_length": len(meta_desc.get("content", "")) if meta_desc else 0,
                "canonical": canonical.get("href", "") if canonical else "",
                "robots": meta_robots.get("content", "") if meta_robots else "",
                "og_title": og_title.get("content", "") if og_title else "",
                "og_description": og_desc.get("content", "") if og_desc else "",
                "has_og_image": bool(og_image),
            }

            # === Headings ===
            headings = {"h1": [], "h2": [], "h3": []}
            for level in ["h1", "h2", "h3"]:
                for tag in soup.find_all(level):
                    text = tag.get_text(strip=True)
                    if text:
                        headings[level].append(text[:150])
            result["headings"] = headings

            # === Images ===
            imgs = soup.find_all("img")
            imgs_without_alt = [i.get("src", "")[:80] for i in imgs if not i.get("alt")]
            result["images"] = {
                "total": len(imgs),
                "missing_alt": len(imgs_without_alt),
                "lazy_loaded": sum(1 for i in imgs if i.get("loading") == "lazy"),
            }

            # === Links ===
            links = soup.find_all("a", href=True)
            internal = [l["href"] for l in links if hostname in l["href"] or l["href"].startswith("/")]
            external = [l["href"] for l in links if l["href"].startswith("http") and hostname not in l["href"]]
            result["links"] = {
                "total": len(links),
                "internal": len(internal),
                "external": len(external),
            }

            # === Forms ===
            forms = soup.find_all("form")
            form_data = []
            for form in forms:
                inputs = form.find_all(["input", "textarea", "select"])
                form_data.append({
                    "inputs": len(inputs),
                    "has_email": any(i.get("type") == "email" or "email" in i.get("name", "").lower() for i in inputs),
                    "action": form.get("action", "")[:80],
                })
            result["forms"] = form_data

            # === CTAs ===
            result["ctas"] = extract_ctas(soup)

            # === Tracking ===
            result["tracking"] = detect_tracking(html)

            # === Schema ===
            result["schema_types"] = extract_schema(soup)

            # === Social Proof ===
            result["social_proof"] = extract_social_proof(soup)

            # === Text Sample (first 800 chars of visible text) ===
            visible_text = soup.get_text(" ", strip=True)
            visible_text = re.sub(r'\s+', ' ', visible_text)
            result["text_sample"] = visible_text[:800]
            result["word_count"] = len(visible_text.split())

            # === SSL ===
            result["ssl"] = check_ssl(hostname)

            # === Quick Scores ===
            seo = result["seo"]
            scores = {}
            scores["title"] = 100 if 50 <= seo["title_length"] <= 60 else (50 if seo["title_length"] > 0 else 0)
            scores["meta_desc"] = 100 if 120 <= seo["meta_description_length"] <= 160 else (50 if seo["meta_description_length"] > 0 else 0)
            scores["h1"] = 100 if len(headings["h1"]) == 1 else (50 if len(headings["h1"]) > 1 else 0)
            scores["ctas"] = min(100, len(result["ctas"]) * 20)
            scores["tracking"] = min(100, len(result["tracking"]) * 33)
            scores["ssl"] = 100 if result["ssl"]["valid"] else 0
            scores["social_proof"] = min(100, (result["social_proof"]["testimonial_elements"] * 20) + (50 if result["social_proof"]["has_star_ratings"] else 0))
            result["scores"] = scores

    except httpx.ConnectError as e:
        result["error"] = f"Connection failed: {str(e)}"
    except httpx.TimeoutException:
        result["error"] = "Request timed out"
    except Exception as e:
        result["error"] = str(e)

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 fetch.py <url> [--full]", file=sys.stderr)
        sys.exit(1)

    url = sys.argv[1]
    full = "--full" in sys.argv
    data = fetch_url(url, full=full)
    print(json.dumps(data, indent=2, default=str))
