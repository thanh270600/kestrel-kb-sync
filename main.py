import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from pprint import pprint

import helpers.date_helper
import helpers.file_helper
import helpers.string_helper
import helpers.validation_helper

from scraper import fetch_articles
from cleaner import clean_and_save
from uploader import sync_articles



def main():
    load_dotenv()
    limit = int(os.getenv("ARTICLE_LIMIT", "40"))
    store_display_name = os.getenv("GEMINI_STORE_DISPLAY_NAME", "kestrel-kb-store")
    api_key = (os.getenv("API_KEY") or os.getenv("API_KEY") or "").strip()

    if not api_key:
        raise ValueError("Missing API key. Set API_KEY or API_KEY.")

    pprint(f"[1/3] Fetching {limit} articles from Zendesk Help Center API...")
    raw_articles = fetch_articles(limit=limit)

    pprint("[2/3] Cleaning HTML to Markdown & computing SHA-256 hashes...")
    cleaned = clean_and_save(raw_articles, output_dir="data/articles")
    pprint(f"      Saved {len(cleaned)} Markdown files to data/articles/")

    pprint(f"[3/3] Syncing delta to Gemini File Search Store ({store_display_name})...")
    report = sync_articles(cleaned, api_key=api_key, store_display_name=store_display_name)
    report["timestamp_utc"] = datetime.now(timezone.utc).isoformat()

    Path("output").mkdir(parents=True, exist_ok=True)
    Path("output/last-run-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    pprint(
        f"DONE | added={report['added']} updated={report['updated']} "
        f"skipped={report['skipped']} | files_uploaded={report['files_uploaded']} "
        f"chunks={report['estimated_chunks_embedded']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())