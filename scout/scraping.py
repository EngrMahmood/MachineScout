import logging
import time
from urllib.parse import quote_plus, urljoin

from bs4 import BeautifulSoup
from curl_cffi import requests as cffi_requests

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 20
DELAY_BETWEEN_REQUESTS = 2


def fetch_html(url):
    """
    Fetch a URL's HTML. Uses curl_cffi's Chrome TLS-fingerprint impersonation
    rather than plain `requests` — sites with basic bot protection (e.g.
    Machinio's Akamai check) reject plain `requests`/urllib traffic outright
    regardless of headers, because the block happens at the TLS handshake
    level, before any HTTP header is even read.
    """
    time.sleep(DELAY_BETWEEN_REQUESTS)
    resp = cffi_requests.get(url, impersonate="chrome", timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.text


def build_search_url(website, keywords):
    query = quote_plus(" ".join(keywords))
    return website.search_url_template.replace("{query}", query)


def _text(node, selector):
    if not selector or node is None:
        return ""
    found = node.select_one(selector)
    return found.get_text(strip=True) if found else ""


def _attr(node, selector, attr, base_url):
    if node is None:
        return ""
    target = node.select_one(selector) if selector else node
    if target is None:
        return ""
    value = target.get(attr, "")
    return urljoin(base_url, value) if value else ""


def scrape_website(website, keywords):
    """
    Scrape a Website's search results page for the given keywords, using the
    website's configured CSS selectors. Returns a list of dicts:
    {title, price, url, image_url, location}

    Raises requests.RequestException on network failure so callers can decide
    how to handle/report it (e.g. per-website failures shouldn't kill an
    entire saved-search run).
    """
    url = build_search_url(website, keywords)
    html = fetch_html(url)
    soup = BeautifulSoup(html, "lxml")

    results = []
    items = soup.select(website.item_selector)
    for item in items:
        title = _text(item, website.title_selector)
        link = _attr(item, website.link_selector, "href", url)
        if not link and item.name == "a":
            link = urljoin(url, item.get("href", ""))
        if not title or not link:
            continue
        results.append(
            {
                "title": title,
                "price": _text(item, website.price_selector),
                "url": link,
                "image_url": _attr(item, website.image_selector, "src", url),
                "location": _text(item, website.location_selector),
            }
        )
    return results
