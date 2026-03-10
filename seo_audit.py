"""
seo_audit.py — Technical SEO audit: robots.txt, sitemap, SSL, page speed, schema.

Usage:
  python3 seo_audit.py https://example.com
  python3 seo_audit.py https://example.com --pagespeed  (includes PageSpeed API)
"""
import sys
import json
import re
from urllib.parse import urlparse, urljoin
from datetime import datetime

try:
    import httpx
    from bs4 import BeautifulSoup
except ImportError:
    print(json.dumps({"error": "Run: pip3 install httpx beautifulsoup4"}))
    sys.exit(1)

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MarketingToolsBot/1.0)"}


def check_robots_txt(base_url: str, client: httpx.Client) -> dict:
    url = urljoin(base_url, "/robots.txt")
    try:
        r = client.get(url, timeout=10)
        if r.status_code == 200:
            content = r.text
            has_sitemap = "sitemap:" in content.lower()
            disallow_all = "disallow: /" in content.lower()
            return {
                "exists": True,
                "has_sitemap_ref": has_sitemap,
                "disallow_all": disallow_all,
                "snippet": content[:300],
            }
        return {"exists": False, "status": r.status_code}
    except Exception as e:
        return {"exists": False, "error": str(e)}


def check_sitemap(base_url: str, client: httpx.Client) -> dict:
    urls_to_try = [
        urljoin(base_url, "/sitemap.xml"),
        urljoin(base_url, "/sitemap_index.xml"),
        urljoin(base_url, "/sitemaps/sitemap.xml"),
    ]
    for url in urls_to_try:
        try:
            r = client.get(url, timeout=10)
            if r.status_code == 200 and ("xml" in r.headers.get("content-type", "") or "<urlset" in r.text or "<sitemapindex" in r.text):
                url_count = r.text.count("<url>")
                sitemap_count = r.text.count("<sitemap>")
                return {
                    "exists": True,
                    "url": url,
                    "url_count": url_count,
                    "is_index": sitemap_count > 0,
                }
        except Exception:
            pass
    return {"exists": False}


def check_pagespeed(url: str, api_key: str = "") -> dict:
    """Check PageSpeed Insights (Google's free API)."""
    api_url = f"https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url={url}&strategy=mobile"
    if api_key:
        api_url += f"&key={api_key}"

    try:
        with httpx.Client(timeout=30) as client:
            r = client.get(api_url)
            if r.status_code == 200:
                data = r.json()
                cats = data.get("lighthouseResult", {}).get("categories", {})
                audits = data.get("lighthouseResult", {}).get("audits", {})

                return {
                    "performance": round((cats.get("performance", {}).get("score", 0) or 0) * 100),
                    "accessibility": round((cats.get("accessibility", {}).get("score", 0) or 0) * 100),
                    "seo": round((cats.get("seo", {}).get("score", 0) or 0) * 100),
                    "best_practices": round((cats.get("best-practices", {}).get("score", 0) or 0) * 100),
                    "lcp": audits.get("largest-contentful-paint", {}).get("displayValue", "unknown"),
                    "fid": audits.get("total-blocking-time", {}).get("displayValue", "unknown"),
                    "cls": audits.get("cumulative-layout-shift", {}).get("displayValue", "unknown"),
                }
    except Exception as e:
        return {"error": str(e)}
    return {"error": "PageSpeed check failed"}


def analyze_page_structure(url: str, client: httpx.Client) -> dict:
    try:
        r = client.get(url, timeout=15, follow_redirects=True)
        soup = BeautifulSoup(r.text, "lxml")
        html_lower = r.text.lower()

        # Canonical
        canonical = soup.find("link", rel="canonical")
        canonical_url = canonical.get("href", "") if canonical else ""

        # Hreflang
        hreflangs = soup.find_all("link", rel="alternate")
        hreflang_count = sum(1 for h in hreflangs if h.get("hreflang"))

        # Structured data
        schemas = []
        for tag in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(tag.string or "")
                if isinstance(data, dict):
                    schemas.append(data.get("@type", "Unknown"))
                elif isinstance(data, list):
                    schemas.extend(item.get("@type", "Unknown") for item in data if isinstance(item, dict))
            except Exception:
                pass

        # Open Graph completeness
        og_tags = ["og:title", "og:description", "og:image", "og:url", "og:type"]
        og_present = [t for t in og_tags if soup.find("meta", property=t)]

        # Twitter Card
        twitter_card = soup.find("meta", attrs={"name": "twitter:card"})

        # Viewport meta (mobile)
        viewport = soup.find("meta", attrs={"name": "viewport"})

        # Heading hierarchy
        headings_order = [tag.name for tag in soup.find_all(re.compile(r'^h[1-6]$'))]

        # Check for multiple H1s
        h1s = soup.find_all("h1")

        # Noindex check
        robots_meta = soup.find("meta", attrs={"name": "robots"})
        robots_content = robots_meta.get("content", "").lower() if robots_meta else ""

        # HTTPS in page resources
        mixed_content = len(re.findall(r'src=["\']http://', r.text))

        return {
            "canonical": canonical_url,
            "canonical_matches": canonical_url == url or canonical_url == url.rstrip("/"),
            "hreflang_count": hreflang_count,
            "schema_types": schemas,
            "og_completeness": f"{len(og_present)}/{len(og_tags)} tags",
            "og_tags_present": og_present,
            "twitter_card": twitter_card.get("content", "") if twitter_card else "",
            "has_viewport_meta": bool(viewport),
            "h1_count": len(h1s),
            "has_noindex": "noindex" in robots_content,
            "has_nofollow": "nofollow" in robots_content,
            "mixed_content_count": mixed_content,
        }
    except Exception as e:
        return {"error": str(e)}


def run_audit(url: str, use_pagespeed: bool = False) -> dict:
    parsed = urlparse(url)
    if not parsed.scheme:
        url = "https://" + url
        parsed = urlparse(url)

    base_url = f"{parsed.scheme}://{parsed.netloc}"

    result = {
        "url": url,
        "base_url": base_url,
        "audited_at": datetime.utcnow().isoformat(),
    }

    with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
        result["robots_txt"] = check_robots_txt(base_url, client)
        result["sitemap"] = check_sitemap(base_url, client)
        result["page_structure"] = analyze_page_structure(url, client)

    if use_pagespeed:
        from config import PAGESPEED_API_KEY
        result["pagespeed"] = check_pagespeed(url, PAGESPEED_API_KEY)

    # Calculate technical score
    scores = {}
    rt = result["robots_txt"]
    sm = result["sitemap"]
    ps = result["page_structure"]

    scores["robots_txt"] = 100 if rt.get("exists") else 0
    scores["sitemap"] = 100 if sm.get("exists") else 0
    scores["canonical"] = 100 if ps.get("canonical") else 0
    scores["og_tags"] = round((len(ps.get("og_tags_present", [])) / 5) * 100)
    scores["mobile_ready"] = 100 if ps.get("has_viewport_meta") else 0
    scores["no_mixed_content"] = 100 if ps.get("mixed_content_count", 0) == 0 else 0
    scores["single_h1"] = 100 if ps.get("h1_count") == 1 else (50 if ps.get("h1_count", 0) > 1 else 0)
    scores["not_noindexed"] = 100 if not ps.get("has_noindex") else 0

    result["technical_score"] = round(sum(scores.values()) / len(scores))
    result["score_breakdown"] = scores

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 seo_audit.py <url> [--pagespeed]", file=sys.stderr)
        sys.exit(1)

    url = sys.argv[1]
    use_ps = "--pagespeed" in sys.argv
    data = run_audit(url, use_pagespeed=use_ps)
    print(json.dumps(data, indent=2, default=str))
