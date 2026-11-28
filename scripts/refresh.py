"""Collect Transport Canada's linked annual road collision tables."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from lxml import html

INDEX = "https://tc.canada.ca/en/road-transportation/statistics-data"
DATA = Path(__file__).resolve().parents[1] / "web/data"
PLACES = dict(CA="Canada", NL="Newfoundland and Labrador", PE="Prince Edward Island", NS="Nova Scotia",
              NB="New Brunswick", QC="Quebec", ON="Ontario", MB="Manitoba", SK="Saskatchewan",
              AB="Alberta", BC="British Columbia", YT="Yukon", NT="Northwest Territories", NU="Nunavut")


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "CoolCode CollisionLedger/1.0"}), timeout=50) as stream:
        return stream.read()


def text(node):
    return " ".join(" ".join(node.itertext()).split())


def discover(content):
    result = {}
    for link in html.fromstring(content).xpath('//a[@href]'):
        title = text(link)
        match = re.fullmatch(r"Canadian motor vehicle traffic collision statistics\s*[:–-]?\s*(\d{4})", title, re.I)
        if match:
            url = urljoin(INDEX, link.get("href"))
            if urlsplit(url).netloc != "tc.canada.ca":
                raise ValueError("Unexpected release host")
            result[match[1]] = url
    if not result:
        raise ValueError("No annual releases discovered")
    return result


def parse_release(year, url, content):
    # UTF-8 is the published encoding. Early pages may use non-breaking spaces and notes in headings.
    page = html.fromstring(content.decode("utf-8-sig"))
    tables = [(t, text(t.find("caption")).lower()) for t in page.xpath("//table[caption]")]
    table, = [t for t, caption in tables if "casualty rates" in caption and year in caption]
    headers = table.xpath(".//thead/tr")
    units = [text(c).lower() for c in headers[0].xpath("th") if c.get("colspan") == "2"]
    pairs = [text(c).lower() for c in headers[1].xpath("th|td") if text(c)]
    if len(units) != 3 or not all(unit in h for unit, h in zip(
        ("per 100,000 population", "per billion vehicle-kilometres", "per 100,000 licensed drivers"), units
    )) or pairs != ["fatalities", "injuries"] * 3:
        raise ValueError(f"{year}: casualty rate column definitions changed")
    rates = {}
    for row in table.xpath(".//tr"):
        cells = row.xpath("./td|./th")
        if len(cells) != 7:
            continue
        values = [text(c) for c in cells]
        location = PLACES.get(values[0], values[0])
        if location not in PLACES.values():
            if not values[0]:
                continue
            raise ValueError(f"{year}: unknown location {location}")
        if location in rates:
            raise ValueError(f"{year}: duplicate {location}")
        amounts = []
        for value in values[1:]:
            if value.lower() in {"..", "n/a", "na", "—", "–", "-"}:
                amounts.append(None)
            elif re.fullmatch(r"[0-9,]+(?:\.\d+)?", value):
                amounts.append(float(Decimal(value.replace(",", ""))))
            else:
                raise ValueError(f"{year}: unexpected rate {value}")
        rates[location] = amounts
    if set(rates) != set(PLACES.values()):
        raise ValueError(f"{year}: incomplete jurisdiction coverage")
    counts_table, = [t for t, caption in tables if "collisions and casualties" in caption and year in caption]
    counts_row, = [r for r in counts_table.xpath(".//tr") if len(r) == 6 and text(r[0]) == year]
    headers = [text(c).lower() for c in counts_table.xpath(".//thead/tr[last()]/*")]
    if len(headers) != 6 or not all(word in header for word, header in zip(
        ["year", "fatal", "injury", "fatalities", "serious", "injuries"], headers
    )):
        raise ValueError(f"{year}: count column definitions changed")
    counts = [int(text(cell).split()[0].replace(",", "")) for cell in counts_row[1:]]
    # Earlier editions put the notes outside the table. Only inspect through the next table.
    fragments = [text(table)]
    for node in table.itersiblings():
        if node.tag == "table" or node.xpath(".//table"):
            break
        fragments.append(text(node))
    notes = " ".join(fragments).lower()
    flags = {}
    if "ontario and alberta are preliminary" in notes:
        flags.update(Ontario="Transport Canada marks this figure preliminary.", Alberta="Transport Canada marks this figure preliminary.")
    if "new brunswick were estimated" in notes:
        flags["New Brunswick"] = "Transport Canada estimated the New Brunswick figures."
    if "manitoba" in notes and "minimal" in notes:
        flags["Manitoba"] = "Changes to collision reporting captured more minor injuries in Manitoba."
    cutoff = re.search(r"received and processed as of ([a-z]+ \d+, \d{4})", notes)
    if cutoff:
        flags["Newfoundland and Labrador"] = f"Includes collision reports processed by {cutoff[1].title()}."
    return dict(year=year, url=url, rates=rates, counts=counts, notes=flags)


def save(name, value):
    file = DATA / name
    temp = file.with_suffix(".tmp")
    temp.write_text(json.dumps(value, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(file)


def main():
    releases = discover(fetch(INDEX))
    old = DATA / "years.json"
    if old.exists():
        for record in json.loads(old.read_text()):
            # The index rotates old releases out. Recheck retained source URLs as well.
            releases.setdefault(record["year"], record["url"])
    def load(year):
        return parse_release(year, releases[year], fetch(releases[year]))
    with ThreadPoolExecutor(max_workers=3) as executor:
        years = list(executor.map(load, sorted(releases, reverse=True)))
    save("years.json", years)
    save("edition.json", dict(retrieved=datetime.now(timezone.utc).date().isoformat(),
                              count=sum(len(y["rates"]) for y in years), start=years[-1]["year"], end=years[0]["year"]))
    print(f"Checked {len(years)} annual reports through {years[0]['year']}")


if __name__ == "__main__":
    main()
