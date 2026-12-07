"""Query the public Suffolk Recorded Land Book Search using its normal UI."""

import argparse
import json
import re
from urllib.parse import urlsplit

ENTRY = "https://www.masslandrecords.com/Suffolk/D/Default.aspx"


def positive_integer(value):
    if not re.fullmatch(r"[0-9]{1,8}", value) or not int(value):
        raise argparse.ArgumentTypeError("Use a positive book or page number")
    return str(int(value))


def lookup(book, page):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        try:
            tab = browser.new_page()
            response = tab.goto(ENTRY, wait_until="domcontentloaded", timeout=20_000)
            if not response or response.status >= 400 or urlsplit(tab.url).hostname != "www.masslandrecords.com":
                raise RuntimeError("The official browser form could not be reached.")
            tab.locator("#SearchCriteriaName1_DDL_SearchName").select_option(label="Book Search", timeout=10_000)
            tab.get_by_text("Page Number:", exact=True).wait_for(timeout=10_000)
            fields = tab.get_by_role("textbox")
            if fields.count() != 2:
                raise RuntimeError("Unexpected deed search form; stopped without submitting.")
            fields.nth(0).fill(book)
            fields.nth(1).fill(page)
            tab.get_by_role("button", name="Search", exact=True).click()
            locator = tab.get_by_role("link", name=f"{book}/{page}", exact=True)
            locator.wait_for(timeout=15_000)
            match = locator.locator("xpath=ancestor::tr[1]")
            cells = match.get_by_role("cell")
            if cells.count() < 5:
                raise RuntimeError("The registry did not return the expected document-index fields.")
            return dict(source=tab.url, book=book, page=page, filed_on=cells.nth(0).inner_text(),
                        document_type=cells.nth(2).inner_text(), town=cells.nth(4).inner_text(),
                        scope="Index hit only; not a title or current ownership determination.")
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("book", type=positive_integer)
    parser.add_argument("page", type=positive_integer)
    args = parser.parse_args()
    print(json.dumps(lookup(args.book, args.page), indent=2))
