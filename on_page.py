"""
on_page.py — On-page SEO and content analysis.

Usage:
  python3 on_page.py https://example.com
"""
import sys
import json
import re
from urllib.parse import urlparse
from collections import Counter
from datetime import datetime

try:
    import httpx
    from bs4 import BeautifulSoup
except ImportError:
    print(json.dumps({"error": "Run: pip3 install httpx beautifulsoup4"}))
    sys.exit(1)

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

STOP_WORDS = set([
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "it", "its", "this", "that", "are",
    "was", "were", "be", "been", "being", "have", "has", "had", "do", "does",
    "did", "will", "would", "could", "should", "may", "might", "shall",
    "not", "no", "nor", "so", "yet", "both", "either", "neither", "whether",
    "we", "our", "us", "your", "their", "they", "he", "she", "you", "i",
    "what", "which", "who", "how", "when", "where", "why",
])


def extract_keywords(text: str, top_n: int = 20) -> list:
    words = re.findall(r'\b[a-z]{3,}\b', text.lower())
    filtered = [w for w in words if w not in STOP_WORDS]
    counts = Counter(filtered)
    return [{"keyword": k, "count": v} for k, v in counts.most_common(top_n)]


def calculate_readability(text: str) -> dict:
    """Rough Flesch-Kincaid readability estimate."""
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
    words = text.split()
    syllables = sum(max(1, len(re.findall(r'[aeiou]+', w.lower()))) for w in words)

    if not sentences or not words:
        return {"score": 0, "grade": "unknown", "avg_sentence_length": 0}

    avg_sentence_length = len(words) / len(sentences)
    avg_syllables_per_word = syllables / len(words)

    # Flesch Reading Ease
    score = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables_per_word)
    score = max(0, min(100, score))

    if score >= 70:
        grade = "easy"
    elif score >= 50:
        grade = "moderate"
    else:
        grade = "difficult"

    return {
        "flesch_score": round(score, 1),
        "grade": grade,
        "avg_sentence_length": round(avg_sentence_length, 1),
        "avg_syllables_per_word": round(avg_syllables_per_word, 2),
    }


def analyze(url: str) -> dict:
    parsed = urlparse(url)
    if not parsed.scheme:
        url = "https://" + url

    result = {"url": url, "analyzed_at": datetime.utcnow().isoformat()}

    try:
        with httpx.Client(headers=HEADERS, timeout=20, follow_redirects=True) as client:
            r = client.get(url)
            soup = BeautifulSoup(r.text, "lxml")

            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()

            visible_text = soup.get_text(" ", strip=True)
            visible_text = re.sub(r'\s+', ' ', visible_text)

            # Title analysis
            title = soup.find("title")
            title_text = title.get_text(strip=True) if title else ""

            # Meta description
            meta = soup.find("meta", attrs={"name": "description"})
            meta_text = meta.get("content", "") if meta else ""

            # Heading structure
            h1s = [h.get_text(strip=True) for h in soup.find_all("h1")]
            h2s = [h.get_text(strip=True)[:100] for h in soup.find_all("h2")]
            h3s = [h.get_text(strip=True)[:100] for h in soup.find_all("h3")]

            # Content depth
            word_count = len(visible_text.split())
            paragraphs = soup.find_all("p")
            avg_para_length = sum(len(p.get_text().split()) for p in paragraphs) / max(1, len(paragraphs))

            # Keyword analysis (from title, headings, body)
            combined_text = f"{title_text} {' '.join(h1s)} {' '.join(h2s)} {visible_text}"
            top_keywords = extract_keywords(combined_text)

            # Readability
            readability = calculate_readability(visible_text)

            # Images
            imgs = soup.find_all("img")
            imgs_without_alt = [i.get("src", "")[:60] for i in imgs if not i.get("alt") and i.get("src")]

            # Internal links (anchor text quality)
            links = soup.find_all("a", href=True)
            parsed_base = urlparse(url)
            internal_links = []
            for link in links:
                href = link.get("href", "")
                anchor = link.get_text(strip=True)[:60]
                if anchor and (href.startswith("/") or parsed_base.netloc in href):
                    internal_links.append({"text": anchor, "href": href[:80]})

            # Check for thin content, duplicate patterns
            issues = []
            if word_count < 300:
                issues.append(f"Thin content: only {word_count} words")
            if len(h1s) == 0:
                issues.append("Missing H1 tag")
            if len(h1s) > 1:
                issues.append(f"Multiple H1 tags ({len(h1s)} found)")
            if len(title_text) < 30:
                issues.append(f"Title too short: {len(title_text)} chars")
            if len(title_text) > 65:
                issues.append(f"Title too long: {len(title_text)} chars (truncated in SERPs)")
            if len(meta_text) < 100:
                issues.append(f"Meta description too short: {len(meta_text)} chars")
            if len(meta_text) > 165:
                issues.append(f"Meta description too long: {len(meta_text)} chars")
            if len(imgs_without_alt) > 0:
                issues.append(f"{len(imgs_without_alt)} images missing alt text")
            if readability["flesch_score"] < 40:
                issues.append(f"Content is hard to read (Flesch score: {readability['flesch_score']})")

            result.update({
                "title": {"text": title_text, "length": len(title_text)},
                "meta_description": {"text": meta_text, "length": len(meta_text)},
                "headings": {"h1": h1s, "h2": h2s[:10], "h3": h3s[:10]},
                "content": {
                    "word_count": word_count,
                    "paragraph_count": len(paragraphs),
                    "avg_paragraph_length": round(avg_para_length, 1),
                    "text_sample": visible_text[:500],
                },
                "keywords": top_keywords,
                "readability": readability,
                "images": {
                    "total": len(imgs),
                    "missing_alt": len(imgs_without_alt),
                },
                "internal_links": internal_links[:15],
                "issues": issues,
            })

    except Exception as e:
        result["error"] = str(e)

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 on_page.py <url>", file=sys.stderr)
        sys.exit(1)

    data = analyze(sys.argv[1])
    print(json.dumps(data, indent=2, default=str))
