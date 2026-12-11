"""Build TouristAttraction JSON-LD for a city guide, and flag entries whose name, URL and description disagree."""
import re
import unicodedata
from urllib.parse import unquote, urlsplit, urlunsplit

CANONICAL_HOST = "airial.travel"
STOP = {"the", "and", "neighborhood", "town", "city", "area", "district"}


def canonical(url: str) -> str:
    p = urlsplit(url)
    return urlunsplit(("https", CANONICAL_HOST, p.path, "", ""))


def words(text: str) -> set[str]:
    text = unicodedata.normalize("NFKD", text.lower()).replace("'", "").replace("\u2019", "")
    return {w for w in re.findall(r"[a-z0-9]+", text) if len(w) > 2 and w not in STOP}


def slug_words(url: str) -> set[str]:
    last = unquote(urlsplit(url).path.rstrip("/").split("/")[-1])
    last = re.sub(r"-[A-Za-z0-9_-]{8}$", "", last)  # drop the 8-char id
    return words(last.replace("-", " "))


def consistency_issues(item: dict) -> list[str]:
    issues = []
    name, slug = words(item["name"]), slug_words(item["url"])
    if name and slug and not name & slug:
        issues.append(f"name/url mismatch: {item['name']!r} links to {sorted(slug)}")
    if urlsplit(item["url"]).netloc != CANONICAL_HOST:
        issues.append(f"non-canonical host: {urlsplit(item['url']).netloc}")
    if not item.get("reviewCount"):
        issues.append("aggregateRating with 0 reviews (ratingValue below worstRating)")
    return issues


def attraction_ld(item: dict) -> dict:
    ld = {
        "@context": "https://schema.org",
        "@type": "TouristAttraction",
        "name": item["name"],
        "description": item["description"],
        "url": canonical(item["url"]),
    }
    if item.get("reviewCount"):  # only publish a rating that has reviews behind it
        ld["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": item["ratingValue"],
            "reviewCount": item["reviewCount"],
            "bestRating": 5,
            "worstRating": 1,
        }
    return ld
