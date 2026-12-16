
import time
import requests
from pprint import pprint

BASE_URL = "https://support.optisigns.com"


def get_json(url, params=None):
    for attempt in range(3):
        try:
            res = requests.get(url, params=params, timeout=20)
            res.raise_for_status()
            return res.json()
        except requests.RequestException as err:
            if attempt == 2:
                raise err
            time.sleep(1 * (attempt + 1))

def parse_article(item):
    if item.get("draft") or not item.get("body") or not item.get("title"):
        return None
    return {
        "id": str(item["id"]),
        "title": item["title"].strip(),
        "html_url": item["html_url"].strip(),
        "updated_at": item.get("updated_at", ""),
        "body_html": item["body"],
    }            

def fetch_articles(limit=40):
    collected = {}
    search_data = get_json(
        f"{BASE_URL}/api/v2/help_center/articles/search.json",
        params={"query": "youtube", "per_page": 3},
    )

    for item in search_data.get("results", []):
        article = parse_article(item)
        if article:
            collected[article["id"]] = article

    next_url = (
        f"{BASE_URL}/api/v2/help_center/en-us/articles.json"
        "?sort_by=updated_at&sort_order=desc&per_page=50"
    )

    while next_url and len(collected) < limit:
        data = get_json(next_url)
        for item in data.get("articles", []):
            article = parse_article(item)
            if article and article["id"] not in collected:
                collected[article["id"]] = article
            if len(collected) >= limit:
                break
        next_url = data.get("next_page")

    return list(collected.values())
  
   