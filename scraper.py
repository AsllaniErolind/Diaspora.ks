"""
Scraper for Kosovo border crossing wait times and road conditions.
Source: Ministria e Puneve te Brendshme (MPB) - Qendra Kombetare per Menaxhim Kufitar
https://mpb.rks-gov.net/

The data lives directly on the MPB homepage in two tables under the
"QENDRA KOMBETARE PER MENAXHIM KUFITAR" section (tabs "Fluksi ne kufi" and
"Gjendja e rrugeve"). This script re-fetches that page on a schedule,
parses both tables, and writes a single data.json that the frontend reads.

NOTE: This is a public-info government site. Be a polite scraper:
- identify yourself with a real User-Agent + contact
- don't poll faster than the source actually updates (it stamps each
  table with "Perditesuar: DD/MM/YYYY HH:MM:SS" - roughly every 15-60 min)
- fail loudly but don't crash the whole pipeline on one bad run (keep last
  good data.json rather than overwriting it with an empty result)
"""

import json
import re
import sys
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

URL = "https://mpb.rks-gov.net/"
OUTPUT_FILE = "data.json"

HEADERS = {
    # Replace the contact URL with your own project repo/site once it exists.
    "User-Agent": (
        "KosovoBorderMonitorBot/1.0 "
        "(+https://github.com/YOUR_USERNAME/kosovo-border-monitor; "
        "contact: YOUR_EMAIL)"
    )
}

REQUEST_TIMEOUT = 20


def fetch_html() -> str:
    resp = requests.get(URL, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.text


def _extract_updated_timestamp(node) -> str | None:
    """Look at the text following a table for 'Perditesuar: ...' style stamps."""
    if node is None:
        return None
    container = node.find_parent() or node
    text = container.get_text(" ", strip=True)
    match = re.search(r"Përditesu\w*:\s*([\d/: ]+)", text)
    return match.group(1).strip() if match else None


def parse_border_flow(soup: BeautifulSoup):
    """Parse the 'FLUKSI NE PIKAT E KALIMIT KUFITAR' table."""
    target = None
    for table in soup.find_all("table"):
        if "Pikat e kalimit kufitar" in table.get_text():
            target = table
            break

    if target is None:
        return [], None

    crossings = []
    rows = target.find_all("tr")
    for row in rows:
        cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        cells = [c for c in cells if c]
        # Data rows: name + 8 numeric columns (vehicles x4, trucks x4)
        if len(cells) == 9 and cells[0] not in ("Pikat e kalimit kufitar",):
            crossings.append(
                {
                    "crossing": cells[0],
                    "vehicles": {
                        "entry_min": cells[1],
                        "exit_min": cells[2],
                        "queue_entry_m": cells[3],
                        "queue_exit_m": cells[4],
                    },
                    "trucks": {
                        "entry_min": cells[5],
                        "exit_min": cells[6],
                        "queue_entry_m": cells[7],
                        "queue_exit_m": cells[8],
                    },
                }
            )

    updated = _extract_updated_timestamp(target)
    return crossings, updated


def parse_road_conditions(soup: BeautifulSoup):
    """Parse the 'GJENDJA E RRUGEVE...' table."""
    target = None
    for table in soup.find_all("table"):
        if "Magjistralja" in table.get_text():
            target = table
            break

    if target is None:
        return [], None

    roads = []
    rows = target.find_all("tr")
    for row in rows:
        cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        cells = [c for c in cells if c]
        if len(cells) == 6 and cells[0] != "Magjistralja":
            roads.append(
                {
                    "road": cells[0],
                    "snow": cells[1],
                    "ice": cells[2],
                    "fog": cells[3],
                    "landslide": cells[4],
                    "passable": cells[5],
                }
            )

    updated = _extract_updated_timestamp(target)
    return roads, updated


def main() -> int:
    try:
        html = fetch_html()
    except requests.RequestException as exc:
        print(f"[scraper] fetch failed: {exc}", file=sys.stderr)
        return 1

    soup = BeautifulSoup(html, "html.parser")

    crossings, border_updated = parse_border_flow(soup)
    roads, road_updated = parse_road_conditions(soup)

    if not crossings and not roads:
        # The page structure probably changed - don't clobber last good data.
        print(
            "[scraper] found 0 crossings and 0 roads - site structure may have "
            "changed. Leaving existing data.json untouched.",
            file=sys.stderr,
        )
        return 1

    output = {
        "scraped_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": URL,
        "border_flow": {
            "source_last_updated": border_updated,
            "crossings": crossings,
        },
        "road_conditions": {
            "source_last_updated": road_updated,
            "roads": roads,
        },
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"[scraper] wrote {len(crossings)} crossings, {len(roads)} roads.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
