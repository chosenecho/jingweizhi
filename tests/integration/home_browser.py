"""Check country discovery and continuity without a network connection."""
from pathlib import Path
import os
import sys
from playwright.sync_api import expect, sync_playwright


def main(site):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("MAP_BROWSER_EXECUTABLE") or None,
                                     args=["--allow-file-access-from-files"])
        for width in (320, 1366):
            page = browser.new_page(viewport={"width":width,"height":800}, offline=True)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto((site / "index.html").as_uri())
            search = page.locator("#findCountry")
            expect(page.locator("#homeStatus")).to_contain_text("249")
            page.locator("#morePlaces").click()
            expect(page.locator("#countryList a")).to_have_count(24)
            for term in ("대한민국","韩国","kor","Korea"):
                search.fill(term)
                expect(page.locator('#countryList a[href$="=KOR"]')).to_be_visible()
            page.select_option("#findRegion", label="北美")
            expect(page.locator("#countryList a")).to_have_count(0)
            search.fill("usa")
            expect(page.locator("#countryList a")).to_have_count(1)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator('#homeMap a[href$="=USA"]').dispatch_event("click")
            expect(page.locator("#countryName")).to_have_text("美国")
            if width < 600:
                page.select_option("#countryJump", "#domain-2")
            else:
                page.click('#countryContents a[href="#domain-2"]')
            page.fill("#searchCountryInput","KOR")
            page.press("#searchCountryInput","Enter")
            expect(page.locator("#countryName")).to_have_text("韩国")
            expect(page.locator("#domain-2")).to_be_in_viewport()
            assert page.url.endswith("#domain-2"), page.url
            assert not errors,errors
            page.close()
            print(width, "country navigation passed")
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
