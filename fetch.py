import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
import requests

URL = "https://content.guardianapis.com/search"
SECTIONS = {
    "sports": "sport|football",
    "entertainment": "film|music|culture",
    "current_affairs": "world|politics|business|technology",
}

def fetch_topic(topic, date, key, limit=15):
    params = {
        "api-key": key,
        "section": SECTIONS[topic],
        "type": "article",
        "from-date": date,
        "to-date": date,
        "page-size": limit,
        "show-fields": "bodyText",
    }
    res = requests.get(URL, params=params, timeout=20)
    res.raise_for_status()

    articles = []
    for item in res.json()["response"]["results"]:
        text = item.get("fields", {}).get("bodyText", "").strip()
        published = item["webPublicationDate"][:10]
        if not text or published != date:
            continue
        articles.append({
            "title": item["webTitle"],
            "url": item["webUrl"],
            "published_date": published,
            "topic": topic,
            "text": text,
        })
    return articles

def fetch_day(date):
    path = Path("data") / f"news_{date}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    key = os.environ["GUARDIAN_API_KEY"]
    articles = []
    for topic in SECTIONS:
        found = fetch_topic(topic, date, key)
        if not found:
            raise RuntimeError(f"No {topic} articles for {date}")
        articles.extend(found)

    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")
    return articles

if __name__ == "__main__":
    articles = fetch_day(sys.argv[1])
    for topic in SECTIONS:
        print(topic, sum(a["topic"] == topic for a in articles))