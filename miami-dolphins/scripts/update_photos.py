#!/usr/bin/env python3
"""Find freely licensed Commons photos for confidently identified players."""

import argparse
import html
import json
import re
import sys
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import unquote, urlencode, urlparse
from urllib.request import Request, urlopen

if __package__:
    from .update_rosters import BASE, FIRST_SEASON, player_identity, rows
else:
    from update_rosters import BASE, FIRST_SEASON, player_identity, rows

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "src/data/photos.json"
USER_AGENT = "MiamiDolphinsRoster/1.0 (https://github.com/AdamBFriedman/Miami-Dolphins)"
WIKIPEDIA = "https://en.wikipedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"
COMMONS = "https://commons.wikimedia.org/w/api.php"


def request_json(url, params):
    request = Request(f"{url}?{urlencode(params)}", headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=120) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code not in (429, 503) or attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))


def chunks(items, size):
    for offset in range(0, len(items), size):
        yield items[offset:offset + size]


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def clean_text(value):
    parser = PlainText()
    parser.feed(value)
    return " ".join(html.unescape(" ".join(parser.parts)).split())


def photo_metadata(info):
    metadata = info.get("extmetadata", {})
    value = lambda key: metadata.get(key, {}).get("value", "")
    license_name = clean_text(value("LicenseShortName"))
    license_url = value("LicenseUrl")
    if license_url.startswith("http://creativecommons.org/"):
        license_url = "https://" + license_url.removeprefix("http://")
    author = clean_text(value("Attribution") or value("Artist"))
    if clean_text(value("Restrictions")):
        return None
    cc_license = re.fullmatch(r"CC BY(?:-SA)? [1-4]\.\d(?: [a-z]{2})?", license_name)
    public_domain = license_name in {"Public domain", "CC0"}
    if cc_license:
        parsed = urlparse(license_url)
        if parsed.scheme != "https" or parsed.netloc != "creativecommons.org" or not parsed.path.startswith("/licenses/"):
            return None
    elif not public_domain:
        return None
    if value("AttributionRequired").lower() == "true" and not author:
        return None
    url = info.get("thumburl") or info.get("url")
    source = info.get("descriptionurl")
    image_url = urlparse(url or "")
    source_url = urlparse(source or "")
    if (image_url.scheme != "https" or image_url.netloc not in {"upload.wikimedia.org", "thumb.wikimedia.org"}
            or source_url.scheme != "https" or source_url.netloc != "commons.wikimedia.org"
            or not source_url.path.startswith("/wiki/File:") or not author):
        return None
    return {
        "url": url,
        "source": source,
        "author": author,
        "license": license_name,
        "licenseUrl": license_url or None,
        "resized": bool(info.get("thumburl")),
    }


def find_identities(years, current_year):
    identities = {}
    for year in years:
        print(f"Reading {year} player identities...", flush=True)
        try:
            for row in rows(f"{BASE}/rosters/roster_{year}.csv"):
                if row.get("team") != "MIA":
                    continue
                key, name, _ = player_identity(row, year)
                birthday = row.get("birth_date", "").strip()
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", birthday):
                    continue
                identities.setdefault(key, set()).add((name, birthday))
        except HTTPError as error:
            if error.code == 404 and year == current_year:
                print(f"No roster published yet for {year}.", file=sys.stderr)
                continue
            raise
    return {key: next(iter(values)) for key, values in identities.items() if len(values) == 1}


def claim_values(entity, property_id):
    return [
        claim.get("mainsnak", {}).get("datavalue", {}).get("value")
        for claim in entity.get("claims", {}).get(property_id, [])
        if claim.get("rank") != "deprecated"
    ]


def find_wikidata_images(identities):
    names = sorted({name for name, _ in identities.values() if "|" not in name})
    candidates = {}
    for number, batch in enumerate(chunks(names, 25), 1):
        print(f"Looking up Wikipedia articles: batch {number}...", flush=True)
        titles = [title for name in batch for title in (name, f"{name} (American football)")]
        result = request_json(WIKIPEDIA, {
            "action": "query", "format": "json", "formatversion": "2",
            "prop": "pageprops", "titles": "|".join(titles), "redirects": 1,
        })
        if "error" in result:
            raise RuntimeError(f"Wikipedia API error: {result['error']}")
        query = result["query"]
        redirects = {item["from"]: item["to"] for item in query.get("normalized", []) + query.get("redirects", [])}
        pages = {page["title"]: page.get("pageprops", {}).get("wikibase_item") for page in query["pages"]}
        for name in batch:
            for title in (name, f"{name} (American football)"):
                seen = set()
                while title in redirects and title not in seen:
                    seen.add(title)
                    title = redirects[title]
                if pages.get(title):
                    candidates.setdefault(name, set()).add(pages[title])

    entity_ids = sorted({entity for values in candidates.values() for entity in values})
    entities = {}
    for number, batch in enumerate(chunks(entity_ids, 50), 1):
        print(f"Checking Wikidata identities: batch {number}...", flush=True)
        result = request_json(WIKIDATA, {
            "action": "wbgetentities", "format": "json", "props": "claims", "ids": "|".join(batch),
        })
        if "error" in result:
            raise RuntimeError(f"Wikidata API error: {result['error']}")
        entities.update(result["entities"])

    images = {}
    for key, (name, birthday) in identities.items():
        matched = []
        for entity_id in candidates.get(name, set()):
            entity = entities.get(entity_id, {})
            dates = [value.get("time", "")[1:11] for value in claim_values(entity, "P569") if isinstance(value, dict)]
            occupations = [value.get("id") for value in claim_values(entity, "P106") if isinstance(value, dict)]
            filenames = [value for value in claim_values(entity, "P18") if isinstance(value, str)]
            if birthday in dates and "Q19204627" in occupations and filenames:
                matched.append(sorted(filenames)[0])
        if len(matched) == 1:
            images[key] = "http://commons.wikimedia.org/wiki/Special:FilePath/" + matched[0]
    return images


def find_commons_metadata(images):
    titles = sorted({
        "File:" + unquote(url.split("/Special:FilePath/", 1)[1])
        for url in images.values() if "/Special:FilePath/" in url
    })
    photos = {}
    for number, batch in enumerate(chunks(titles, 25), 1):
        print(f"Checking Commons photo licences: batch {number}...", flush=True)
        result = request_json(COMMONS, {
            "action": "query", "format": "json", "formatversion": "2",
            "prop": "imageinfo", "titles": "|".join(batch),
            "iiprop": "url|extmetadata", "iiurlwidth": 400, "iilimit": 1,
        })
        if "error" in result:
            raise RuntimeError(f"Commons API error: {result['error']}")
        for page in result["query"]["pages"]:
            if page.get("imageinfo"):
                photo = photo_metadata(page["imageinfo"][0])
                if photo:
                    photos[page["title"].replace("_", " ")] = photo
    return {
        key: photos[title]
        for key, url in images.items()
        if (title := ("File:" + unquote(url.split("/Special:FilePath/", 1)[1])).replace("_", " ")) in photos
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recent", action="store_true", help="Refresh players from this year and the previous year")
    args = parser.parse_args()
    current_year = datetime.now(timezone.utc).year
    existing = json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.exists() else None
    if args.recent and not existing:
        raise FileNotFoundError("Full photo index is required before a recent refresh")
    identities = find_identities(range(FIRST_SEASON, current_year + 1), current_year)
    refreshed_keys = identities.keys()
    if args.recent:
        recent = find_identities(range(max(FIRST_SEASON, current_year - 1), current_year + 1), current_year)
        refreshed_keys = recent.keys()
        identities = {key: value for key, value in recent.items() if identities.get(key) == value}
    if not identities:
        raise ValueError("No player identities found")
    matches = find_wikidata_images(identities)
    photos = find_commons_metadata(matches)
    data = {"photos": dict(existing["photos"]) if args.recent else {}}
    for key in refreshed_keys:
        data["photos"].pop(key, None)
    data["photos"].update(photos)
    data["photos"] = dict(sorted(data["photos"].items()))
    if not existing or existing.get("photos") != data["photos"]:
        data["generatedAt"] = datetime.now(timezone.utc).isoformat()
    else:
        data["generatedAt"] = existing.get("generatedAt")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Saved {len(data['photos'])} credited player photos to {OUTPUT}")


if __name__ == "__main__":
    main()
