import hashlib
import re
from pathlib import Path
from bs4 import BeautifulSoup
from markdownify import markdownify

NOISE_TAGS = ["nav", "header", "footer", "aside", "script", "style", "noscript", "svg", "form"]
NOISE_RE = re.compile(
    r"(^|[-_\s])(ad|ads|banner|promo|nav|navbar|footer|sidebar|cookie|breadcrumb|related-articles)($|[-_\s])",
    re.IGNORECASE,
)


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:80] or "article"


def compute_sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def get_code_lang(el):
    code = el.find("code") if el.name == "pre" else el
    for cls in (code.get("class", []) if code else []):
        if cls.startswith("language-"):
            return cls.replace("language-", "")
    return ""


def html_to_markdown(html):
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup.find_all(NOISE_TAGS):
        tag.decompose()

    bad_tags = []
    for tag in soup.find_all(True):
        if not tag.attrs:
            continue
        classes = " ".join(tag.get("class", []))
        tag_id = str(tag.get("id") or "")
        if NOISE_RE.search(classes) or NOISE_RE.search(tag_id):
            bad_tags.append(tag)
    for tag in bad_tags:
        tag.decompose()

    for span in soup.find_all(["span", "font"]):
        span.unwrap()
    for img in soup.find_all("img"):
        alt = (img.get("alt") or "").strip()
        img.replace_with(f"[Image: {alt}]" if alt else "")

    md = markdownify(
        str(soup),
        heading_style="ATX",
        bullets="-",
        code_language_callback=get_code_lang,
    )
    md = md.replace("\r\n", "\n").replace("\u00a0", " ")
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip()


def clean_and_save(articles, output_dir="data/articles"):
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    cleaned_list = []

    for art in articles:
        body_md = html_to_markdown(art["body_html"])
        filename = f"{art['id']}-{slugify(art['title'])}.md"

        full_md = (
            f"# {art['title']}\n\n"
            f"- **Article URL:** {art['html_url']}\n"
            f"- **Article ID:** {art['id']}\n"
            f"- **Last Updated:** {art['updated_at']}\n\n"
            f"---\n\n"
            f"{body_md}\n\n"
            f"---\n"
            f"Article URL: {art['html_url']}\n"
        )

        file_path = out_path / filename
        file_path.write_text(full_md, encoding="utf-8")

        cleaned_list.append({
            "id": art["id"],
            "title": art["title"],
            "html_url": art["html_url"],
            "updated_at": art["updated_at"],
            "filename": filename,
            "file_path": str(file_path),
            "markdown": full_md,
            "content_hash": compute_sha256(full_md),
        })

    return cleaned_list