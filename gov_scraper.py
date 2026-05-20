import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://www.gov.uk"
START_URL = "https://www.gov.uk/workplace-pensions"
HEADERS = {"User-Agent": "Mozilla/5.0 (research bot; pension RAG project)"}


def fetch_page(url: str) -> BeautifulSoup | None:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        print(f"  Failed to fetch {url}: {e}")
        return None


def discover_subpages(soup: BeautifulSoup, start_url: str) -> list[str]:
    """Extract all sub-page URLs from the contents list on a gov.uk guide page."""
    urls = [start_url]

    contents = soup.find("ol", class_="gem-c-contents-list__list")
    if not contents:
        return urls

    for a in contents.find_all("a", href=True):
        href = a["href"]
        full_url = urljoin(BASE_URL, href)
        parsed = urlparse(full_url)
        # Only keep gov.uk pages under the same path
        if parsed.netloc == "www.gov.uk" and full_url not in urls:
            urls.append(full_url)

    return urls


def extract_page_content(soup: BeautifulSoup, url: str) -> Document | None:
    """Pull clean text from the main content area of a gov.uk page."""
    # Page title
    title_tag = soup.find("h1")
    title = title_tag.get_text(strip=True) if title_tag else ""

    # Section heading within guide (e.g. "What your employer must do")
    section_tag = soup.find("span", class_="gem-c-title__context")
    guide_title = section_tag.get_text(strip=True) if section_tag else title

    # Main body content lives inside .govuk-govspeak or .gem-c-govspeak
    body_div = soup.find("div", class_="govuk-govspeak") or soup.find(
        "div", class_="gem-c-govspeak"
    )
    if not body_div:
        print(f"  No content div found at {url}")
        return None

    # Remove nav, breadcrumbs, print links
    for tag in body_div.find_all(["nav", "aside"]):
        tag.decompose()

    text = body_div.get_text(separator="\n", strip=True)
    if not text:
        return None

    return Document(
        page_content=text,
        metadata={
            "source": url,
            "title": title,
            "guide_title": guide_title,
            "source_type": "gov_uk",
        },
    )


def scrape_gov_uk_guide(start_url: str = START_URL) -> list[Document]:
    """Scrape the main page and all sub-pages of a gov.uk guide."""
    print(f"Fetching guide index: {start_url}")
    soup = fetch_page(start_url)
    if not soup:
        return []

    urls = discover_subpages(soup, start_url)
    print(f"Found {len(urls)} pages to scrape: {urls}")

    documents = []

    for i, url in enumerate(urls):
        print(f"  [{i+1}/{len(urls)}] Scraping: {url}")

        if i == 0:
            page_soup = soup  # already fetched
        else:
            time.sleep(0.5)  # polite delay
            page_soup = fetch_page(url)
            if not page_soup:
                continue

        doc = extract_page_content(page_soup, url)
        if doc:
            documents.append(doc)
            print(f"    Extracted {len(doc.page_content)} chars — '{doc.metadata['title']}'")

    print(f"\nScraped {len(documents)} pages total")
    return documents


def add_to_vector_store(documents: list[Document], persist_directory: str = "db/chroma_db"):
    """Add scraped documents to the existing ChromaDB collection."""
    print(f"Adding {len(documents)} gov.uk documents to ChromaDB at {persist_directory}...")

    embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")

    db = Chroma(
        persist_directory=persist_directory,
        embedding_function=embedding_model,
        collection_metadata={"hnsw:space": "cosine"},
    )

    db.add_documents(documents)
    print(f"Done. Collection now has documents from gov.uk.")
    return db


if __name__ == "__main__":
    docs = scrape_gov_uk_guide()
    if docs:
        add_to_vector_store(docs)
