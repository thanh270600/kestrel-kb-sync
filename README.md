# kestrel-kb-sync

Help Center scraper, HTML-to-Markdown normalizer, and stateless daily delta uploader for **Google Gemini File Search**.

## Chunking & Sync Strategy

- **Scrape & Clean (`scraper.py`, `cleaner.py`)**: Pulls 40 published articles via Zendesk Help Center API (seeding key topics like YouTube + latest updates), strips nav/ads/scripts/inline clutter, preserves headings, fenced code blocks, and relative links, and pins `Article URL:` at both the top and bottom of each `<slug>.md` for accurate citations.
- **Chunking Strategy**: Uses Gemini File Search server-side `white_space_config` with **`max_tokens_per_chunk=500`** and **`max_overlap_tokens=80`** (~16% overlap). Procedural support sections typically span 250–400 words, so 500-token chunks keep each procedure self-contained while 80-token overlap preserves context across chunk boundaries.
- **Stateless Delta Sync (`uploader.py`)**: Stores `article_id` and SHA-256 `content_hash` in each remote document's `custom_metadata`. Each daily run compares fresh hashes against remote metadata, skips unchanged files, replaces updated files (`delete(force=True)` + re-upload), and uploads new ones — logging `added`, `updated`, `skipped`, `files_uploaded`, and `estimated_chunks_embedded`.

## Setup & How to Run Locally

Requires **Python 3.10+** (for `google-genai>=1.49.0`) or **Docker**.

```bash
cp .env.sample .env
# Set API_KEY in .env

python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python main.py                                    # Scrape, clean, and delta-sync to Gemini Store
python ask.py "How do I add a YouTube video?"     # CLI sanity check with verbatim system prompt
pytest -v                                         # Run unit tests (cleaner + delta + chunking)
```

### Docker (Runs Once, Exits 0)

```bash
docker build -t kestrel-kb-sync .
docker run --rm -e API_KEY="$GEMINI_API_KEY" kestrel-kb-sync main.py
```

## Daily Job & Logs

- **Schedule**: GitHub Actions daily cron (`0 2 * * *` UTC) builds and runs `Dockerfile` via `.github/workflows/daily-sync.yml`, printing `added / updated / skipped` counts and publishing `output/last-run-report.json`.
- **Job Logs & Last Run Artifact**: `https://github.com/thanh270600/kestrel-kb-sync/actions`

## Assistant Sanity Check

Tested in Google AI Studio against `fileSearchStores/kestrelkbstore-qo0c0e5x4q9s` with `"How do I add a YouTube video?"`:

![Assistant Sanity Check](docs/assistant-sanity-check.jpeg)
