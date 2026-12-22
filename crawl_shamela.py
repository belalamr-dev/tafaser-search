"""Step 1, HTML crawling: requests + BeautifulSoup on tafsir books at shamela.ws.

    python crawl_shamela.py [pages per book, default 60]

Saves to data/shamela_documents.json (2 books x 60 = 120 pages).
This was our first way of collecting data. The website's index uses the documents from crawl.py,
because they are split by ayah instead of by printed page.
"""
import json
import os
import sys
import time

import requests
from bs4 import BeautifulSoup

BOOKS = [(8473, "تفسير ابن كثير"), (42, "تفسير السعدي")]


def parse_page(html):
    """Title and text of one book page, or None if it has no text."""
    soup = BeautifulSoup(html, "html.parser")
    wrapper = soup.find(id="wrapper") or soup
    paragraphs = []
    for div in wrapper.find_all("div", class_="nass"):
        for part in div.find_all("p") or [div]:
            text = " ".join(part.get_text(" ", strip=True).split())
            if text:
                paragraphs.append(text)
    if not paragraphs:
        return None
    title = " ".join(soup.title.get_text().split()) if soup.title else ""
    return {"title": title, "text": "\n".join(paragraphs)}


def main():
    pages = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0 (CS418 student project)"
    docs = []
    for book, name in BOOKS:
        for n in range(1, pages + 1):
            url = f"https://shamela.ws/book/{book}/{n}"
            try:
                r = session.get(url, timeout=20)
                r.raise_for_status()
            except requests.RequestException as error:
                print("skipped", url, error)
                continue
            page = parse_page(r.content)
            if page:
                docs.append({"id": f"{book}_{n}", "url": url, "title": page["title"] or f"{name} {n}",
                             "text": page["text"]})
            time.sleep(0.25)  # be polite to the server
        print(name, "done,", len(docs), "documents so far")
    os.makedirs("data", exist_ok=True)
    with open("data/shamela_documents.json", "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
