from difflib import SequenceMatcher
import os
import json
import re
import time
from datetime import datetime
import feedparser
from pydantic import BaseModel, Field
from typing import Literal
from google import genai
from google.genai import types

CategoryType = Literal[
    "Ελλάδα", "Κρήτη", "Χανιά", "Κίσσαμος", "Πλατανιάς",
    "Αποκόρωνας", "Αστυνομικά", "Πολιτισμός", "Αθλητικά", "Τουριστικά"
]

class RewrittenArticle(BaseModel):
    is_relevant: bool = Field(description="True αν είναι πραγματική είδηση για Χανιά, Κρήτη ή σημαντική είδηση Ελλάδας. False αν είναι lifestyle, κουτσομπολιό, διαφημιστικό ή άσχετο διεθνές.")
    title: str = Field(description="Πρωτότυπος, ελκυστικός SEO τίτλος στα Ελληνικά")
    summary: str = Field(description="Σύντομη περίληψη 1-2 προτάσεων για την αρχική σελίδα")
    content_html: str = Field(description="Το άρθρο αναδιατυπωμένο σε καθαρό δημοσιογραφικό ύφος, χωρισμένο σε παραγράφους <p>...</p>")
    category: CategoryType = Field(description="Η πιο ταιριαστή κατηγορία από τη λίστα")
    slug: str = Field(description="URL slug με λατινικούς χαρακτήρες και παύλες, π.χ. troxaio-sta-xania")

RSS_FEEDS = [
    {"name": "Flashnews", "url": "https://flashnews.gr/feed/"},
    {"name": "Zarpa News", "url": "https://zarpanews.gr/feed/"},
    {"name": "Χανιώτικα Νέα", "url": "https://www.haniotika-nea.gr/feed/"},
    {"name": "Αγώνας της Κρήτης", "url": "https://agonaskritis.gr/feed/"},
    {"name": "Kriti24", "url": "https://www.kriti24.gr/feed/"},
    {"name": "Παρακρητικά", "url": "https://www.parakritika.gr/feed/"},
    {"name": "Επαρχίες", "url": "https://eparxies.gr/feed/"},
    {"name": "ΕΡΤ News", "url": "https://www.ertnews.gr/feed/"},
    {"name": "Ναυτεμπορική", "url": "https://www.naftemporiki.gr/feed/"},
]

DATA_FILE = "data/articles.json"

def load_articles():
    if not os.path.exists(DATA_FILE):
        os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_articles(articles):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)

def clean_slug(slug: str) -> str:
    slug = slug.lower().strip()
    slug = re.sub(r"[^a-z0-9-]", "-", slug)
    return re.sub(r"-+", "-", slug).strip("-")

def rewrite_with_ai(client: genai.Client, raw_title: str, raw_summary: str) -> RewrittenArticle:
    prompt = f"""
    Είσαι αρχισυντάκτης τοπικού ειδησεογραφικού portal στα Χανιά.
    Αξιολόγησε την παρακάτω είδηση:
    1. Αν είναι lifestyle, κουτσομπολιό διασήμων, συνταγές, ζώδια ή άσχετη διεθνής είδηση χωρίς ενδιαφέρον για τα Χανιά/Κρήτη, βάλε is_relevant = false.
    2. Αν είναι σοβαρή τοπική είδηση (Χανιά, Κίσσαμος, Πλατανιάς, Αποκόρωνας, Κρήτη) ή σημαντική είδηση Ελλάδας, βάλε is_relevant = true και ξαναγράψ' την από την αρχή με δικά σου λόγια (100% πρωτότυπο κείμενο, καθαρό δημοσιογραφικό ύφος).

    Κανόνες κατηγοριοποίησης:
    - Αν αφορά συγκεκριμένο δήμο (Κίσσαμος, Πλατανιάς, Αποκόρωνας), προτίμησε την αντίστοιχη κατηγορία.
    - Αν αφορά αστυνομικό δελτίο, τροχαία, συλλήψεις ή πυροσβεστική, βάλε "Αστυνομικά".
    - Αν αφορά εκδηλώσεις, συναυλίες, θέατρο, βιβλία, βάλε "Πολιτισμός".
    - Αν αφορά ομάδες/αγώνες, βάλε "Αθλητικά".
    - Αν αφορά τουρισμό, αφίξεις, ξενοδοχεία, παραλίες, βάλε "Τουριστικά".
    - Αλλιώς επίλεξε ανάμεσα σε "Χανιά", "Κρήτη" ή "Ελλάδα".

    Αρχικός Τίλος: {raw_title}
    Αρχικό Κείμενο: {raw_summary}
    """

    models_to_try = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash-lite"]
    last_error = None

    for model_name in models_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=RewrittenArticle,
                        temperature=0.4,
                    ),
                )
                return RewrittenArticle.model_validate_json(response.text)
            except Exception as e:
                last_error = e
                time.sleep(3)

    raise last_error


def extract_image(entry, soup=None):
    import re
    if hasattr(entry, "media_content") and entry.media_content:
        url = entry.media_content[0].get("url", "")
        if url.startswith("http"):
            return url
    if hasattr(entry, "enclosures") and entry.enclosures:
        url = entry.enclosures[0].get("href", "")
        if url.startswith("http"):
            return url
    html_blob = ""
    if hasattr(entry, "content") and entry.content:
        html_blob += entry.content[0].get("value", "")
    html_blob += getattr(entry, "summary", "") + getattr(entry, "description", "")
    m = re.search(r"<img[^>]+src=[\"\'](https?://[^\"\']+)[\"\']", html_blob, re.I)
    if m:
        return m.group(1)
    if soup:
        og = soup.find("meta", property="og:image")
        if og and og.get("content", "").startswith("http"):
            return og["content"]
    return ""

def is_duplicate_topic(new_title, articles, threshold=0.52):
    import re
    from difflib import SequenceMatcher
    nt = new_title.lower().strip()
    n_words = set(w for w in re.findall(r"[α-ωάέήίόύώϊϋΐΰa-z0-9]{5,}", nt))
    for art in articles[:60]:
        ot = art.get("title", "").lower().strip()
        if SequenceMatcher(None, nt, ot).ratio() >= threshold:
            return True
        o_words = set(w for w in re.findall(r"[α-ωάέήίόύώϊϋΐΰa-z0-9]{5,}", ot))
        if n_words and o_words:
            overlap = len(n_words & o_words) / min(len(n_words), len(o_words))
            if overlap >= 0.55 and len(n_words & o_words) >= 2:
                return True
    return False

def run():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Λείπει το GEMINI_API_KEY!")

    client = genai.Client(api_key=api_key)
    articles = load_articles()
    existing_links = {a["source_url"] for a in articles}
    new_count = 0

    for feed_info in RSS_FEEDS:
        print(f"Έλεγχος: {feed_info['name']}...")
        feed = feedparser.parse(feed_info["url"])

        for entry in feed.entries[:4]:
            link = entry.get("link", "")
            if not link or link in existing_links:
                continue

            raw_title = entry.get("title", "")
            raw_text = entry.get("summary", entry.get("description", ""))

            try:
                ai_article = rewrite_with_ai(client, raw_title, raw_text)
                existing_links.add(link)
                if not ai_article.is_relevant:
                    print(f"  [-] Παραλείφθηκε (εκτός θεματολογίας): {raw_title[:50]}...")
                    continue

                article_record = {
                    "id": len(articles) + 1,
                    "title": ai_article.title,
                    "slug": clean_slug(ai_article.slug),
                    "summary": ai_article.summary,
                    "content_html": ai_article.content_html,
                    "category": ai_article.category,
                    "source_name": feed_info["name"],
                    "source_url": link,
                "image_url": extract_image(entry),
                    "published_at": datetime.now().isoformat(),
                }
                articles.insert(0, article_record)
                new_count += 1
                print(f"  [+] Νέο άρθρο ({ai_article.category}): {ai_article.title}")
                time.sleep(2)
            except Exception as e:
                print(f"  [!] Σφάλμα στο '{raw_title}': {e}")

    # Κρατάμε τα πιο πρόσφατα 300 άρθρα για να μένει γρήγορο το static site
    if new_count > 0:
        save_articles(articles[:300])
    print(f"Ολοκληρώθηκε. Προστέθηκαν {new_count} νέα άρθρα.")

if __name__ == "__main__":
    run()
