"""
competitors.py — Analyze and compare competitor websites.

Usage:
  python3 competitors.py https://mysite.com https://competitor1.com https://competitor2.com
"""
import sys
import json
import re
from urllib.parse import urlparse
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import httpx
    from bs4 import BeautifulSoup
except ImportError:
    print(json.dumps({"error": "Run: pip3 install httpx beautifulsoup4"}))
    sys.exit(1)

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

PRICING_PATTERNS = [
    r'\$[\d,]+(?:\.\d{2})?(?:/(?:mo|month|yr|year|user|seat|license))?',
    r'£[\d,]+(?:\.\d{2})?',
    r'€[\d,]+(?:\.\d{2})?',
    r'free(?:mium)?',
    r'contact (?:us )?for (?:pricing|quote)',
    r'starting (?:at|from)',
]

TRUST_SIGNALS = [
    "ssl", "secure", "guarantee", "certified", "award", "iso", "gdpr",
    "soc 2", "hipaa", "bbb", "verified", "trusted by",
]


def scan_site(url: str) -> dict:
    parsed = urlparse(url)
    if not parsed.scheme:
        url = "https://" + url
        parsed = urlparse(url)

    result = {
        "url": url,
        "domain": parsed.netloc,
        "error": None,
    }

    try:
        with httpx.Client(headers=HEADERS, timeout=20, follow_redirects=True) as client:
            r = client.get(url)
            soup = BeautifulSoup(r.text, "lxml")
            html_lower = r.text.lower()

            # Value proposition (hero section / H1)
            h1 = soup.find("h1")
            h2s = [h.get_text(strip=True)[:120] for h in soup.find_all("h2")][:5]
            value_prop = h1.get_text(strip=True) if h1 else ""

            # Pricing indicators
            pricing_found = []
            for pattern in PRICING_PATTERNS:
                matches = re.findall(pattern, html_lower, re.IGNORECASE)
                pricing_found.extend(matches[:3])

            # Features / benefits listed
            feature_els = soup.find_all(class_=re.compile(r"feature|benefit|capability|highlight", re.I))
            features = [el.get_text(strip=True)[:80] for el in feature_els[:10] if el.get_text(strip=True)]

            # CTAs
            ctas = []
            for btn in soup.find_all(["button", "a"]):
                text = btn.get_text(strip=True)[:60]
                if text and any(kw in text.lower() for kw in ["start", "try", "get", "sign", "demo", "free", "buy", "shop"]):
                    ctas.append(text)
            ctas = list(dict.fromkeys(ctas))[:5]

            # Trust signals
            trust_found = [t for t in TRUST_SIGNALS if t in html_lower]

            # Testimonials / social proof
            testimonial_els = soup.find_all(class_=re.compile(r"testimonial|review|quote", re.I))
            customer_count_match = re.search(r'([\d,]+\+?)\s*(?:customers?|users?|companies?|businesses?)', html_lower)

            # Navigation items (reveals product areas)
            nav = soup.find("nav") or soup.find(class_=re.compile(r"nav|menu|header", re.I))
            nav_items = []
            if nav:
                for a in nav.find_all("a"):
                    text = a.get_text(strip=True)[:40]
                    if text and len(text) > 2:
                        nav_items.append(text)

            # Page speed proxy (response time)
            import time
            start = time.time()
            client.get(url)
            response_time = round(time.time() - start, 2)

            # Tech stack hints
            tech = []
            if "wordpress" in html_lower or "wp-content" in html_lower:
                tech.append("WordPress")
            if "shopify" in html_lower:
                tech.append("Shopify")
            if "hubspot" in html_lower:
                tech.append("HubSpot")
            if "react" in html_lower or "__NEXT_DATA__" in r.text:
                tech.append("React/Next.js")
            if "intercom" in html_lower:
                tech.append("Intercom")

            result.update({
                "value_proposition": value_prop,
                "sub_headings": h2s,
                "pricing_indicators": pricing_found[:5],
                "has_free_tier": any("free" in p.lower() for p in pricing_found),
                "features_found": features,
                "primary_ctas": ctas,
                "trust_signals": trust_found,
                "testimonial_elements": len(testimonial_els),
                "customer_count": customer_count_match.group(0) if customer_count_match else "",
                "navigation_items": nav_items[:10],
                "tech_stack": tech,
                "response_time_s": response_time,
                "title": soup.find("title").get_text(strip=True) if soup.find("title") else "",
            })

    except Exception as e:
        result["error"] = str(e)

    return result


def compare(urls: list) -> dict:
    if not urls:
        return {"error": "No URLs provided"}

    result = {
        "analyzed_at": datetime.utcnow().isoformat(),
        "sites": [],
    }

    # Fetch all sites in parallel
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(scan_site, url): url for url in urls}
        for future in as_completed(futures):
            result["sites"].append(future.result())

    # Sort to maintain original order
    url_order = {url: i for i, url in enumerate(urls)}
    result["sites"].sort(key=lambda s: url_order.get(s["url"], 999))

    # Comparison summary
    if len(result["sites"]) > 1:
        primary = result["sites"][0]
        competitors = result["sites"][1:]

        # Find positioning gaps
        primary_ctas = set(c.lower() for c in primary.get("primary_ctas", []))
        comp_ctas = set()
        for c in competitors:
            comp_ctas.update(ct.lower() for ct in c.get("primary_ctas", []))

        result["comparison"] = {
            "primary_site": primary["domain"],
            "competitor_count": len(competitors),
            "avg_competitor_trust_signals": round(
                sum(len(c.get("trust_signals", [])) for c in competitors) / max(1, len(competitors)), 1
            ),
            "competitors_with_free_tier": sum(1 for c in competitors if c.get("has_free_tier")),
            "cta_gaps": list(comp_ctas - primary_ctas)[:5],
        }

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 competitors.py <primary_url> [competitor1] [competitor2] ...", file=sys.stderr)
        sys.exit(1)

    urls = sys.argv[1:]
    data = compare(urls)
    print(json.dumps(data, indent=2, default=str))
