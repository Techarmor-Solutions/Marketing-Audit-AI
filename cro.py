"""
cro.py — Conversion Rate Optimization and landing page analysis.

Usage:
  python3 cro.py https://example.com
"""
import sys
import json
import re
from urllib.parse import urlparse
from datetime import datetime

try:
    import httpx
    from bs4 import BeautifulSoup
except ImportError:
    print(json.dumps({"error": "Run: pip3 install httpx beautifulsoup4"}))
    sys.exit(1)

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

URGENCY_WORDS = ["limited", "expires", "today only", "hurry", "last chance", "ending soon",
                 "only left", "spots left", "act now", "don't miss", "deadline"]
SCARCITY_WORDS = ["only", "left in stock", "limited spots", "few remaining", "selling out"]
TRUST_ELEMENTS = ["ssl", "secure", "money-back", "guarantee", "refund", "privacy", "no credit card"]
OBJECTION_WORDS = ["no contract", "cancel anytime", "free trial", "no setup fee", "no commitment",
                   "risk-free", "satisfaction guaranteed"]

PRIMARY_CTA_WORDS = ["get started", "start free", "sign up", "try free", "free trial",
                     "buy now", "add to cart", "book demo", "schedule demo", "get demo",
                     "download", "get access", "join now", "start today"]


def analyze(url: str) -> dict:
    parsed = urlparse(url)
    if not parsed.scheme:
        url = "https://" + url

    result = {"url": url, "analyzed_at": datetime.utcnow().isoformat()}

    try:
        with httpx.Client(headers=HEADERS, timeout=20, follow_redirects=True) as client:
            r = client.get(url)
            soup = BeautifulSoup(r.text, "lxml")
            html_lower = r.text.lower()
            text_lower = soup.get_text(" ", strip=True).lower()

            # === Hero Section ===
            h1 = soup.find("h1")
            hero_cta = None
            hero_section = soup.find(class_=re.compile(r"hero|banner|jumbotron|intro", re.I))
            if hero_section:
                for btn in hero_section.find_all(["button", "a"]):
                    t = btn.get_text(strip=True)
                    if t and len(t) > 2:
                        hero_cta = t[:60]
                        break

            # === All CTAs ===
            all_ctas = []
            seen = set()
            for el in soup.find_all(["button", "a", "input"]):
                if el.name == "input" and el.get("type") not in ("submit", "button"):
                    continue
                text = el.get("value", "") if el.name == "input" else el.get_text(strip=True)
                text = text[:60]
                if not text or len(text) < 2 or text in seen:
                    continue
                is_primary = any(kw in text.lower() for kw in PRIMARY_CTA_WORDS)
                if is_primary:
                    seen.add(text)
                    all_ctas.append({"text": text, "type": "primary"})

            # General CTAs
            for el in soup.find_all(["button"]):
                text = el.get_text(strip=True)[:60]
                if text and text not in seen:
                    seen.add(text)
                    all_ctas.append({"text": text, "type": "secondary"})

            # === Forms ===
            forms = soup.find_all("form")
            form_analysis = []
            for form in forms:
                inputs = form.find_all("input", type=lambda t: t not in ("hidden", "submit", None) or t is None)
                visible_inputs = [i for i in inputs if i.get("type") != "hidden"]
                submit = form.find(["input", "button"], type=lambda t: t in ("submit", "button") or t is None)

                form_analysis.append({
                    "field_count": len(visible_inputs),
                    "has_email": any(i.get("type") == "email" or "email" in i.get("name", "").lower() for i in visible_inputs),
                    "has_phone": any("phone" in i.get("name", "").lower() or "tel" in i.get("type", "") for i in visible_inputs),
                    "submit_text": submit.get("value") or submit.get_text(strip=True) if submit else "",
                    "friction_level": "high" if len(visible_inputs) > 5 else ("medium" if len(visible_inputs) > 3 else "low"),
                })

            # === Social Proof ===
            testimonials = soup.find_all(class_=re.compile(r"testimonial|review|quote|customer-story", re.I))
            ratings = re.findall(r'\d+\.?\d*\s*/\s*5|\d+\.?\d*\s*stars?', text_lower)
            logos = soup.find_all(class_=re.compile(r"logo|brand|partner|client-logo", re.I))

            # Customer numbers
            customer_match = re.search(r'([\d,]+\+?)\s*(?:customers?|users?|companies?|teams?)', text_lower)

            # === Trust Signals ===
            trust_found = [t for t in TRUST_ELEMENTS if t in text_lower]
            objections_addressed = [o for o in OBJECTION_WORDS if o in text_lower]

            # === Urgency / Scarcity ===
            urgency_found = [u for u in URGENCY_WORDS if u in text_lower]
            scarcity_found = [s for s in SCARCITY_WORDS if s in text_lower]

            # === Above-the-fold estimate ===
            # Approximate: look at first 3000 chars of HTML
            above_fold_html = r.text[:3000].lower()
            has_cta_above_fold = any(kw in above_fold_html for kw in PRIMARY_CTA_WORDS)
            has_h1_above_fold = "<h1" in above_fold_html

            # === Video / Media ===
            has_video = bool(soup.find(["video", "iframe"]))

            # === Pop-ups / Exit Intent ===
            has_popup = bool(re.search(r'popup|modal|overlay|lightbox|exit.?intent', html_lower))

            # === Chat Widget ===
            has_chat = bool(re.search(r'intercom|drift|crisp|tawk|livechat|freshchat|zendesk.chat', html_lower))

            # === Scoring ===
            scores = {
                "hero_clarity": 80 if (h1 and len(h1.get_text()) > 10) else 20,
                "cta_strength": min(100, len([c for c in all_ctas if c["type"] == "primary"]) * 25),
                "cta_above_fold": 100 if has_cta_above_fold else 0,
                "form_friction": 100 if (not forms or all(f["friction_level"] == "low" for f in form_analysis)) else (50 if any(f["friction_level"] == "medium" for f in form_analysis) else 20),
                "social_proof": min(100, (len(testimonials) * 15) + (50 if ratings else 0) + (min(30, len(logos) * 5))),
                "trust_signals": min(100, len(trust_found) * 25),
                "objection_handling": min(100, len(objections_addressed) * 33),
                "urgency": min(100, (len(urgency_found) + len(scarcity_found)) * 33),
            }

            overall_score = round(sum(scores.values()) / len(scores))

            # Issues found
            issues = []
            if not has_cta_above_fold:
                issues.append("No CTA above the fold — visitors must scroll to find action")
            if not has_h1_above_fold:
                issues.append("H1 not visible above fold — value prop unclear immediately")
            if forms and all(f["field_count"] > 5 for f in form_analysis):
                issues.append("High-friction forms — too many required fields")
            if len(testimonials) == 0:
                issues.append("No testimonials detected — missing social proof")
            if not trust_found:
                issues.append("No trust signals (money-back guarantee, SSL badges, etc.)")
            if not objections_addressed:
                issues.append("No objection handling (no 'cancel anytime', 'no credit card', etc.)")

            result.update({
                "hero": {
                    "h1": h1.get_text(strip=True) if h1 else "",
                    "primary_cta": hero_cta,
                    "has_cta_above_fold": has_cta_above_fold,
                },
                "ctas": all_ctas[:15],
                "primary_cta_count": len([c for c in all_ctas if c["type"] == "primary"]),
                "forms": form_analysis,
                "social_proof": {
                    "testimonial_count": len(testimonials),
                    "has_ratings": bool(ratings),
                    "rating_snippets": ratings[:3],
                    "logo_count": len(logos),
                    "customer_stat": customer_match.group(0) if customer_match else "",
                },
                "trust_signals": trust_found,
                "objections_addressed": objections_addressed,
                "urgency_elements": urgency_found,
                "scarcity_elements": scarcity_found,
                "has_video": has_video,
                "has_popup": has_popup,
                "has_chat": has_chat,
                "scores": scores,
                "overall_score": overall_score,
                "issues": issues,
            })

    except Exception as e:
        result["error"] = str(e)

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 cro.py <url>", file=sys.stderr)
        sys.exit(1)

    data = analyze(sys.argv[1])
    print(json.dumps(data, indent=2, default=str))
