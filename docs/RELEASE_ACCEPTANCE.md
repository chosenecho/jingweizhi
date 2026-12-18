# Single-site release acceptance

Run after the release tree is assembled. The command performs offline data/API
checks and a small Chromium smoke in both direct file-URL delivery and local
HTTP delivery. It does not collect data or modify the site.

    $env:PYTHONPATH = "$PWD/.deps"
    $env:MAP_BROWSER_EXECUTABLE = "$env:LOCALAPPDATA/ms-playwright/chromium-1228/chrome-win64/chrome.exe"
    python -X utf8 tests/integration/release_acceptance.py dist/release-20261217/site --report dist/release-20261217/acceptance.json

The report is written outside the published site. Acceptance fails on missing
or extra country, indicator, observation, flag, exclusion, or map records. It
compares indicator metadata, source identifiers and URLs, years, latest values,
rankings, zeroes and observed values with the generated canonical artifacts.
The four excluded ISO entries are excluded from backend-result expectations in
accordance with the query contract. Missing values are checked as missing and
never converted to zero. Map chunk hashes, counts, IDs, coordinates, GeoJSON
geometry and backend payloads are all checked. The single-object lookup is
sampled because each call reads all map chunks.

The browser smoke opens the home page and checks its ranking and guide links,
then opens the ranking page, one country page and the globe page where present. It checks the
page structure, viewport overflow, failed requests and script errors. The
browser aborts external requests and allows local site requests for both modes. Playwright and a Chromium
installation must be available in the test environment.

This test does not replace the site integrity/checksum validator, deployment
verification, or a full regression suite. Record anything not run alongside
the acceptance report.
