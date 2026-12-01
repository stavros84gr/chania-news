import os
import json
import html
from datetime import datetime

DATA_FILE = "data/articles.json"
OUT_DIR = "public"

CATEGORY_IMAGES = {
    "Χανιά": [
        "https://images.unsplash.com/photo-1589802829985-817e51171b92?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1601581875309-fafbf2d3ed3a?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1530841377377-3ff06c0ca713?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1516483638261-f4dbaf036963?auto=format&fit=crop&w=900&q=80",
    ],
    "Κίσσαμος": [
        "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1544551763-46a013bb70d5?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1519046904884-53103b34b206?auto=format&fit=crop&w=900&q=80",
    ],
    "Πλατανιάς": [
        "https://images.unsplash.com/photo-1519046904884-53103b34b206?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=900&q=80",
    ],
    "Αποκόρωνας": [
        "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=900&q=80",
    ],
    "Κρήτη": [
        "https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1590523741831-ab7e8b8f9c7f?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?auto=format&fit=crop&w=900&q=80",
    ],
    "Ελλάδα": [
        "https://images.unsplash.com/photo-1555993539-1732b0258235?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1503152394-c571994fd383?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1529156069898-49953e39b3ac?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1541888946425-d81bb19240f5?auto=format&fit=crop&w=900&q=80",
    ],
    "Αστυνομικά": [
        "https://images.unsplash.com/photo-1589578527966-fdac0f44566c?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1453873531674-2151bcd01707?auto=format&fit=crop&w=900&q=80",
    ],
    "Πολιτισμός": [
        "https://images.unsplash.com/photo-1514525253161-7a46d19cd819?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1507676184212-d03ab07a01bf?auto=format&fit=crop&w=900&q=80",
    ],
    "Αθλητικά": [
        "https://images.unsplash.com/photo-1579952363873-27f3bade9f55?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1517649763962-0c623066013b?auto=format&fit=crop&w=900&q=80",
    ],
    "Τουριστικά": [
        "https://images.unsplash.com/photo-1502920917128-1aa500764cbd?auto=format&fit=crop&w=900&q=80",
        "https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=900&q=80",
    ],
}

CATEGORIES = [
    "Όλα", "Χανιά", "Κίσσαμος", "Πλατανιάς", "Αποκόρωνας",
    "Κρήτη", "Ελλάδα", "Αστυνομικά", "Πολιτισμός", "Αθλητικά", "Τουριστικά"
]

def get_images(art):
    imgs = CATEGORY_IMAGES.get(art.get("category"), CATEGORY_IMAGES["Χανιά"])
    fallback = imgs[art.get("id", 0) % len(imgs)] if isinstance(imgs, list) else imgs
    primary = art.get("image_url", "").strip()
    if primary.startswith("http"):
        return primary, fallback
    return fallback, fallback

def format_date(iso_str):
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%d/%m/%Y • %H:%M")
    except Exception:
        return ""

def build():
    if not os.path.exists(DATA_FILE):
        print("Δεν βρέθηκε το articles.json")
        return

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        articles = json.load(f)

    os.makedirs(f"{OUT_DIR}/article", exist_ok=True)

    for art in articles:
        img, fallback_img = get_images(art)
        safe_title = html.escape(art["title"])
        safe_summary = html.escape(art["summary"])
        date_str = format_date(art.get("published_at", ""))

        article_html = f"""<!DOCTYPE html>
<html lang="el">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{safe_title} | Χανιά Νέα</title>
  <meta name="description" content="{safe_summary}">
  <meta property="og:title" content="{safe_title}">
  <meta property="og:description" content="{safe_summary}">
  <meta property="og:image" content="{img}">
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 font-sans">
  <header class="bg-blue-950 text-white shadow-md">
    <div class="max-w-4xl mx-auto px-4 py-4 flex justify-between items-center">
      <a href="../index.html" class="text-2xl font-extrabold tracking-tight">ΧΑΝΙΑ<span class="text-sky-400">ΝΕΑ</span></a>
      <a href="../index.html" class="text-sm bg-blue-800 hover:bg-blue-700 px-3 py-1.5 rounded-lg transition">← Όλες οι ειδήσεις</a>
    </div>
  </header>

  <main class="max-w-3xl mx-auto px-4 py-8">
    <article class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">
      <img src="{img}" onerror="this.onerror=null;this.src='{fallback_img}';" alt="{safe_title}" class="w-full h-72 object-cover">
      <div class="p-6 md:p-8">
        <div class="flex items-center gap-3 text-xs text-slate-500 mb-3">
          <span class="bg-sky-100 text-sky-800 font-semibold px-2.5 py-1 rounded-full">{art["category"]}</span>
          <span>{date_str}</span>
        </div>
        <h1 class="text-2xl md:text-3xl font-bold leading-snug mb-4 text-slate-900">{safe_title}</h1>
        <p class="text-lg text-slate-600 font-medium mb-6 border-l-4 border-sky-500 pl-4">{safe_summary}</p>
        <div class="prose max-w-none text-slate-800 space-y-4 leading-relaxed text-base">
          {art["content_html"]}
        </div>
        <div class="mt-8 pt-4 border-t border-slate-100 text-sm text-slate-500 flex justify-between items-center">
          <span>Πηγή πληροφοριών: <a href="{art["source_url"]}" target="_blank" rel="nofollow noopener" class="text-sky-700 underline hover:text-sky-900">{art["source_name"]}</a></span>
        </div>
      </div>
    </article>
  </main>
</body>
</html>"""

        with open(f"{OUT_DIR}/article/{art['slug']}.html", "w", encoding="utf-8") as af:
            af.write(article_html)

    cat_buttons = "\n".join([
        f'<button onclick="filterCat(\'{c}\')" class="cat-btn px-3.5 py-1.5 rounded-full text-sm font-medium transition {"bg-sky-500 text-white" if c == "Όλα" else "bg-blue-900/60 text-sky-100 hover:bg-blue-800"}" data-cat="{c}">{c}</button>'
        for c in CATEGORIES
    ])

    cards = []
    for art in articles:
        img, fallback_img = get_images(art)
        safe_title = html.escape(art["title"])
        safe_summary = html.escape(art["summary"])
        date_str = format_date(art.get("published_at", ""))
        cards.append(f"""
        <article class="news-card bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden flex flex-col hover:shadow-md transition" data-cat="{art["category"]}" data-search="{safe_title.lower()} {safe_summary.lower()}">
          <a href="article/{art['slug']}.html" class="block overflow-hidden h-48 bg-slate-200">
            <img src="{img}" onerror="this.onerror=null;this.src='{fallback_img}';" alt="{safe_title}" class="w-full h-full object-cover hover:scale-105 transition duration-300">
          </a>
          <div class="p-5 flex-1 flex flex-col">
            <div class="flex items-center justify-between text-xs text-slate-500 mb-2">
              <span class="bg-sky-100 text-sky-800 font-semibold px-2.5 py-0.5 rounded-full">{art["category"]}</span>
              <span>{date_str}</span>
            </div>
            <h2 class="text-lg font-bold text-slate-900 mb-2 line-clamp-2 hover:text-sky-700">
              <a href="article/{art['slug']}.html">{safe_title}</a>
            </h2>
            <p class="text-sm text-slate-600 line-clamp-3 mb-4 flex-1">{safe_summary}</p>
            <a href="article/{art['slug']}.html" class="text-sm font-semibold text-sky-600 hover:text-sky-800 inline-flex items-center">Διαβάστε περισσότερα →</a>
          </div>
        </article>""")

    cards_html = "\n".join(cards)

    index_html = f"""<!DOCTYPE html>
<html lang="el">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Χανιά Νέα - Ειδήσεις από τα Χανιά και την Κρήτη</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 font-sans">
  <header class="bg-blue-950 text-white sticky top-0 z-50 shadow-lg">
    <div class="max-w-6xl mx-auto px-4 py-4">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
        <a href="index.html" class="text-3xl font-extrabold tracking-tight">ΧΑΝΙΑ<span class="text-sky-400">ΝΕΑ</span></a>
        <input type="text" id="searchInput" onkeyup="applyFilters()" placeholder="Αναζήτηση ειδήσεων..." class="bg-blue-900/70 text-white placeholder-sky-300/70 px-4 py-2 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-sky-400 w-full md:w-72">
      </div>
      <nav class="flex gap-2 overflow-x-auto pb-1 no-scrollbar">
        {cat_buttons}
      </nav>
    </div>
  </header>

  <main class="max-w-6xl mx-auto px-4 py-8">
    <div id="newsGrid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {cards_html}
    </div>
  </main>

  <footer class="bg-slate-900 text-slate-400 text-center py-6 text-sm mt-12">
    <p>© {datetime.now().year} Χανιά Νέα — Αυτόματη Ενημέρωση Τοπικής Επικαιρότητας</p>
  </footer>

  <script>
    let currentCat = 'Όλα';
    function filterCat(cat) {{
      currentCat = cat;
      document.querySelectorAll('.cat-btn').forEach(btn => {{
        if (btn.dataset.cat === cat) {{
          btn.className = 'cat-btn px-3.5 py-1.5 rounded-full text-sm font-medium transition bg-sky-500 text-white';
        }} else {{
          btn.className = 'cat-btn px-3.5 py-1.5 rounded-full text-sm font-medium transition bg-blue-900/60 text-sky-100 hover:bg-blue-800';
        }}
      }});
      applyFilters();
    }}

    function applyFilters() {{
      const q = document.getElementById('searchInput').value.toLowerCase();
      document.querySelectorAll('.news-card').forEach(card => {{
        const matchCat = (currentCat === 'Όλα' || card.dataset.cat === currentCat);
        const matchSearch = card.dataset.search.includes(q);
        card.style.display = (matchCat && matchSearch) ? 'flex' : 'none';
      }});
    }}
  </script>
</body>
</html>"""

    with open(f"{OUT_DIR}/index.html", "w", encoding="utf-8") as idxf:
        idxf.write(index_html)

    print(f"Το site χτίστηκε επιτυχώς ({len(articles)} άρθρα στον φάκελο public/).")

if __name__ == "__main__":
    build()
