import os
import json
import re
from datetime import datetime
import feedparser
from pydantic import BaseModel, Field
from typing import Literal
from google import genai
from google.genai import types

# 1. Οι 10 κατηγορίες του site
CategoryType = Literal[
    "Ελλάδα",
    "Κρήτη",
    "Χανιά",
    "Κίσσαμος",
    "Πλατανιάς",
    "Αποκόρωνας",
    "Αστυνομικά",
    "Πολιτισμός",
    "Αθλητικά",
    "Τουριστικά",
]

# 2. Δομή εξόδου που υποχρεώνουμε το AI να επιστρέφει (JSON)
class RewrittenArticle(BaseModel):
    title: str = Field(description="Πρωτότυπος, ελκυστικός SEO τίτλος στα Ελληνικά")
    summary: str = Field(description="Σύντομη περίληψη 1-2 προτάσεων για την αρχική σελίδα")
    content_html: str = Field(description="Το άρθρο αναδιατυπωμένο σε καθαρό δημοσιογραφικό ύφος, χωρισμένο σε παραγράφους <p>...</p>")
    category: CategoryType = Field(description="Η πιο ταιριαστή κατηγορία από τη λίστα")
    slug: str = Field(description="URL slug με λατινικούς χαρακτήρες και παύλες, π.χ. troxaio-sta-xania")

# 3. Λίστα με RSS feeds (Πρόσθεσε εδώ τα /feed/ των χανιώτικων & κρητικών sites που προτιμάς)
RSS_FEEDS = [
    {"name": "Πηγή Χανίων 1", "url": "https://BALE-EDO-TO-RSS-FEED.gr/feed/"},
    {"name": "Πηγή Χανίων 2", "url": "https://BALE-EDO-DEYTERO-RSS.gr/feed/"},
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
    Είσαι έμπειρος συντάκτης τοπικού ειδησεογραφικού portal στα Χανιά.
    Διάβασε την παρακάτω είδηση και ξαναγράψ' την από την αρχή με δικά σου λόγια, 
    ώστε να είναι 100% πρωτότυπο κείμενο (χωρίς αντιγραφή φράσεων), αντικειμενικό και ευανάγνωστο.
    
    Κανόνες κατηγοριοποίησης:
    - Αν αφορά συγκεκριμένο δήμο (Κίσσαμος, Πλατανιάς, Αποκόρωνας), προτίμησε την αντίστοιχη κατηγορία.
    - Αν αφορά αστυνομικό δελτίο, τροχαία, συλλήψεις ή πυροσβεστική, βάλε "Αστυνομικά".
    - Αν αφορά εκδηλώσεις, συναυλίες, θέατρο, βιβλία, βάλε "Πολιτισμός".
    - Αν αφορά ομάδες/αγώνες, βάλε "Αθλητικά".
    - Αν αφορά τουρισμό, αφίξεις, ξενοδοχεία, παραλίες, βάλε "Τουριστικά".
    - Αλλιώς επίλεξε ανάμεσα σε "Χανιά", "Κρήτη" ή "Ελλάδα".

    Αρχικός Τίτλος: {raw_title}
    Αρχικό Κείμενο: {raw_summary}
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=RewrittenArticle,
            temperature=0.4,
        ),
    )
    return RewrittenArticle.model_validate_json(response.text)

def run():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Λείπει το GEMINI_API_KEY από τα environment variables!")

    client = genai.Client(api_key=api_key)
    articles = load_articles()
    existing_links = {a["source_url"] for a in articles}
    new_count = 0

    for feed_info in RSS_FEEDS:
        if "BALE-EDO" in feed_info["url"]:
            continue
        print(f"Έλεγχος: {feed_info['name']}...")
        feed = feedparser.parse(feed_info["url"])

        # Ελέγχουμε τα 5 πιο πρόσφατα άρθρα κάθε πηγής
        for entry in feed.entries[:5]:
            link = entry.get("link", "")
            if not link or link in existing_links:
                continue

            raw_title = entry.get("title", "")
            raw_text = entry.get("summary", entry.get("description", ""))

            try:
                ai_article = rewrite_with_ai(client, raw_title, raw_text)
                article_record = {
                    "id": len(articles) + 1,
                    "title": ai_article.title,
                    "slug": clean_slug(ai_article.slug),
                    "summary": ai_article.summary,
                    "content_html": ai_article.content_html,
                    "category": ai_article.category,
                    "source_name": feed_info["name"],
                    "source_url": link,
                    "published_at": datetime.now().isoformat(),
                }
                articles.insert(0, article_record)
                existing_links.add(link)
                new_count += 1
                print(f"  [+] Νέο άρθρο ({ai_article.category}): {ai_article.title}")
            except Exception as e:
                print(f"  [!] Σφάλμα στο '{raw_title}': {e}")

    if new_count > 0:
        save_articles(articles)
    print(f"Ολοκληρώθηκε. Προστέθηκαν {new_count} νέα άρθρα.")

if __name__ == "__main__":
    run()