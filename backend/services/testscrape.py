import re
import requests
from bs4 import BeautifulSoup

URL = "https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html"
MD = "backend/data/schemes.md"

def norm(s):
    return re.sub(r"\W+", "", s).lower()

soup = BeautifulSoup(requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30).content, "html.parser")
for t in soup(["script", "style"]):
    t.decompose()

md = norm(open(MD, encoding="utf-8").read())
pieces = soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "td", "th"])

missing = 0
for el in pieces:
    if el.find(["p", "li", "td", "th", "table"]):
        continue
    text = norm(el.get_text(" ", strip=True))
    if len(text) > 15 and text not in md:
        missing += 1
        print("MISSING:", text[:120])

print("Checked", len(pieces), "elements, missing", missing)