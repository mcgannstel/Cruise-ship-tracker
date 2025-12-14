# scraper.py
import re
import time
import requests
from bs4 import BeautifulSoup

BASE = "https://www.cruisemapper.com"

# Pretend to be a normal browser
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_passenger_range(text: str):
    """
    From something like 'Passengers 2158 - 2590' or 'Passengers 88'
    return (min_passengers, max_passengers) as ints or (None, None).
    """
    if not text:
        return None, None

    nums = re.findall(r"\d+", text)
    if not nums:
        return None, None

    if len(nums) == 1:
        val = int(nums[0])
        return val, val

    return int(nums[0]), int(nums[1])


def scrape_ships_page(page: int = 1):
    """
    Scrape a single /ships?page=X list page.
    Returns a list of dicts. If we get blocked (403), returns [].
    """
    url = f"{BASE}/ships?page={page}"
    print(f"Scraping list page: {url}")

    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
    except requests.RequestException as e:
        print(f"Request error on {url}: {e}")
        return []

    if resp.status_code == 403:
        print(f"❌ Got 403 Forbidden for {url}, skipping this page.")
        return []

    if resp.status_code != 200:
        print(f"❌ Got status {resp.status_code} for {url}, skipping.")
        return []

    soup = BeautifulSoup(resp.text, "lxml")

    ship_items = soup.select(".shipListItem")
    ships = []

    for item in ship_items:
        # Ship name + URL
        name_tag = item.select_one("h3 > a")
        if not name_tag:
            continue

        ship_name = name_tag.get_text(strip=True)
        ship_rel = name_tag.get("href", "")
        ship_url = BASE + ship_rel

        # Cruise line
        line_tag = item.select_one("a.labelCategory")
        if line_tag:
            cruise_line = line_tag.get_text(strip=True)
            line_rel = line_tag.get("href", "")
            cruise_line_url = BASE + line_rel
        else:
            cruise_line = None
            cruise_line_url = None

        # Specs table inside this item (if present)
        year_built = None
        age = None
        passengers_min = None
        passengers_max = None

        table = item.select_one("table")
        if table:
            specs = {}
            for row in table.select("tr"):
                cells = [td.get_text(strip=True) for td in row.select("td")]
                if len(cells) == 2:
                    key, value = cells
                    specs[key] = value

            # e.g. "2005 / Age : 19"
            year_text = specs.get("Year build") or ""
            nums = re.findall(r"\d+", year_text)
            if len(nums) >= 1:
                year_built = int(nums[0])
            if len(nums) >= 2:
                age = int(nums[1])

            pax_text = specs.get("Passengers") or ""
            passengers_min, passengers_max = parse_passenger_range(pax_text)

        ships.append(
            {
                "name": ship_name,
                "ship_url": ship_url,
                "cruise_line": cruise_line,
                "cruise_line_url": cruise_line_url,
                "year_built": year_built,
                "age": age,
                "passengers_min": passengers_min,
                "passengers_max": passengers_max,
            }
        )

    print(f"✅ Found {len(ships)} ships on page {page}")
    return ships


def scrape_many_pages(start_page: int = 1, end_page: int = 3, delay: float = 1.0):
    """
    Scrape multiple list pages and combine results.
    Returns a list of ship dicts.
    """
    all_ships = []
    for page in range(start_page, end_page + 1):
        page_ships = scrape_ships_page(page)
        if not page_ships:
            # If a page fails with 403 or other error, just continue
            print(f"⚠️ No ships returned for page {page}")
        all_ships.extend(page_ships)
        time.sleep(delay)
    return all_ships
