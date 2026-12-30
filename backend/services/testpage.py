import requests
from bs4 import BeautifulSoup

url = "https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html"
r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
print("Status:", r.status_code, "Length:", len(r.content))
soup = BeautifulSoup(r.content, "html.parser")
print("tables:", len(soup.find_all("table")))
print("divs:", len(soup.find_all("div")))
print("iframes:", len(soup.find_all("iframe")))
print(soup.get_text(" ", strip=True)[:500])