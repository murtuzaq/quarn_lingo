import csv
import html
import re
import sys
import time
import urllib.request
from pathlib import Path

BASE_URL = "https://corpus.quran.com/verbs.jsp?page={page}"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "verbs.csv"
ROW_PATTERN = re.compile(
    r'<td class="at">(.*?)</td>\s*<td class="at">(.*?)</td>\s*<td>(.*?)</td>\s*<td>(\d+)</td>\s*<td><a [^>]*>(.*?)</a></td>',
    re.S,
)
TOTAL_PATTERN = re.compile(r"of <b>(\d+)</b>")
PAGE_SIZE = 50
DELAY_SECONDS = 1.0


def fetch_page(page):
    request = urllib.request.Request(BASE_URL.format(page=page), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        page_html = response.read().decode("utf-8")
    return page_html


def parse_rows(page_html):
    rows = []
    for verb, root, form, frequency, translation in ROW_PATTERN.findall(page_html):
        rows.append((html.unescape(verb).strip(), html.unescape(root).strip(), form.strip(), int(frequency), html.unescape(translation).strip()))
    return rows


def read_total(page_html):
    match = TOTAL_PATTERN.search(page_html)
    return int(match.group(1))


def scrape_all():
    first_page = fetch_page(1)
    total = read_total(first_page)
    page_count = (total + PAGE_SIZE - 1) // PAGE_SIZE
    rows = parse_rows(first_page)
    for page in range(2, page_count + 1):
        time.sleep(DELAY_SECONDS)
        rows.extend(parse_rows(fetch_page(page)))
        print(f"page {page}/{page_count}", file=sys.stderr)
    return rows, total


def write_csv(rows):
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["rank", "verb_arabic", "root", "form", "frequency", "translation"])
        for rank, row in enumerate(rows, start=1):
            writer.writerow([rank, *row])


def main():
    rows, total = scrape_all()
    if len(rows) != total:
        sys.exit(f"expected {total} verbs, parsed {len(rows)}")
    write_csv(rows)
    print(f"wrote {len(rows)} verbs to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
