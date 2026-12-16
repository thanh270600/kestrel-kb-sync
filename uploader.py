import math
import os
import time
from dotenv import load_dotenv
from google import genai
from pprint import pprint


def estimate_chunks(markdown_text, max_tokens=500, overlap=80):
    words = markdown_text.split()
    if not words:
        return 0
    approx_tokens = math.ceil(len(words) * 1.3)
    if approx_tokens <= max_tokens:
        return 1
    stride = max(1, max_tokens - overlap)
    return 1 + math.ceil((approx_tokens - max_tokens) / stride)


def compute_delta(articles, remote_docs):
    added = []
    updated = []
    skipped = []

    for art in articles:
        old = remote_docs.get(art["id"])
        if old is None:
            added.append(art)
        elif old["content_hash"] != art["content_hash"]:
            updated.append((art, old["doc_name"]))
        else:
            skipped.append(art)

    return {"added": added, "updated": updated, "skipped": skipped}


def get_or_create_store(client, display_name):
    for store in client.file_search_stores.list():
        if store.display_name == display_name:
            return store.name
    created = client.file_search_stores.create(config={"display_name": display_name})
    return created.name


def fetch_remote_docs(client, store_name):
    remote = {}
    for doc in client.file_search_stores.documents.list(parent=store_name):
        meta = {}
        for item in doc.custom_metadata or []:
            if item.key and item.string_value is not None:
                meta[item.key] = item.string_value
        if "article_id" in meta and "content_hash" in meta:
            remote[meta["article_id"]] = {
                "doc_name": doc.name,
                "content_hash": meta["content_hash"],
            }
    return remote


def upload_one_file(client, store_name, article, max_tokens=500, overlap=80):
    op = client.file_search_stores.upload_to_file_search_store(
        file=article["file_path"],
        file_search_store_name=store_name,
        config={
            "display_name": article["filename"],
            "mime_type": "text/markdown",
            "chunking_config": {
                "white_space_config": {
                    "max_tokens_per_chunk": max_tokens,
                    "max_overlap_tokens": overlap,
                }
            },
            "custom_metadata": [
                {"key": "article_id", "string_value": article["id"]},
                {"key": "content_hash", "string_value": article["content_hash"]},
                {"key": "updated_at", "string_value": article["updated_at"]},
                {"key": "article_url", "string_value": article["html_url"]},
            ],
        },
    )

    while not op.done:
        time.sleep(2)
        op = client.operations.get(op)

    if op.error:
        raise RuntimeError(f"Error embedding file {article['filename']}: {op.error}")

    chunks = estimate_chunks(article["markdown"], max_tokens, overlap)
    pprint(f"  + Uploaded & embedded: {article['filename']} (~{chunks} chunks)")
    return chunks


def sync_articles(articles, api_key, store_display_name="kestrel-kb-store"):
    client = genai.Client(api_key=api_key)
    store_name = get_or_create_store(client, store_display_name)
    remote_docs = fetch_remote_docs(client, store_name)

    plan = compute_delta(articles, remote_docs)

    pprint(f"Store: {store_name} (contains {len(remote_docs)} files)")
    pprint(
        f"Delta analysis: added={len(plan['added'])}, "
        f"updated={len(plan['updated'])}, skipped={len(plan['skipped'])}"
    )

    files_uploaded = 0
    total_chunks = 0

    for art in plan["added"]:
        total_chunks += upload_one_file(client, store_name, art)
        files_uploaded += 1

    for art, old_doc_name in plan["updated"]:
        client.file_search_stores.documents.delete(
            name=old_doc_name, config={"force": True}
        )
        pprint(f"  - Delete old version in store: {old_doc_name}")
        total_chunks += upload_one_file(client, store_name, art)
        files_uploaded += 1

    return {
        "store_name": store_name,
        "scraped_total": len(articles),
        "added": len(plan["added"]),
        "updated": len(plan["updated"]),
        "skipped": len(plan["skipped"]),
        "files_uploaded": files_uploaded,
        "estimated_chunks_embedded": total_chunks,
    }