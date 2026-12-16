
from cleaner import compute_sha256, html_to_markdown, slugify
from uploader import compute_delta, estimate_chunks


def test_html_to_markdown():
    html = """
    <nav>Top Menu Noise</nav>
    <div class="ad-banner">Promo Ad</div>
    <script>alert(1)</script>

    <h2>Add a YouTube Video</h2>
    <p>
        Read <a href="/hc/en-us/articles/123-guide">Getting Started</a> first.
    </p>

    <img alt="YouTube App Icon" src="https://example.com/icon.png" />

    <pre><code class="language-bash">docker run kestrel</code></pre>

    <footer>Footer Copyright</footer>
    """

    markdown = html_to_markdown(html)

    # Check content
    assert "## Add a YouTube Video" in markdown
    assert "[Getting Started](/hc/en-us/articles/123-guide)" in markdown
    assert "[Image: YouTube App Icon]" in markdown
    assert "```bash\ndocker run kestrel\n```" in markdown

    # Check unwanted content is removed
    assert "Top Menu Noise" not in markdown
    assert "Promo Ad" not in markdown
    assert "Footer Copyright" not in markdown


def test_compute_delta():
    articles = [
        {"id": "1", "content_hash": "hash_same"},
        {"id": "2", "content_hash": "hash_new"},
        {"id": "3", "content_hash": "hash_new"},
    ]

    remote_docs = {
        "1": {
            "doc_name": "stores/s1/documents/d1",
            "content_hash": "hash_same",
        },
        "2": {
            "doc_name": "stores/s1/documents/d2",
            "content_hash": "hash_old",
        },
    }

    result = compute_delta(articles, remote_docs)

    assert [article["id"] for article in result["added"]] == ["3"]

    assert result["updated"] == [
        (articles[1], "stores/s1/documents/d2")
    ]

    assert [article["id"] for article in result["skipped"]] == ["1"]


def test_slugify():
    result = slugify("How to: Add YouTube (v2)!")

    assert result == "how-to-add-youtube-v2"


def test_compute_sha256():
    result = compute_sha256("hello")

    assert len(result) == 64


def test_estimate_chunks():
    assert estimate_chunks("", 500, 80) == 0
    assert estimate_chunks("short sentence here", 500, 80) == 1

    text = " ".join(["word"] * 900)

    assert estimate_chunks(text, 500, 80) == 3
