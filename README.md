# Collision Ledger

[Compare annual Canadian road casualty rates](https://coolcode.ca/collisionledger/).

<!-- coolcode:guide -->
Choose a province or territory, then switch between rates per resident, distance driven and licensed driver. Each place has a history with the matching national rate, a link to the annual report and available reporting notes.
<!-- /coolcode:guide -->

Transport Canada publishes annual [Canadian Motor Vehicle Traffic Collision Statistics](https://tc.canada.ca/en/road-transportation/statistics-data) in cooperation with the Canadian Council of Motor Transport Administrators. The saved edition includes all ten provinces, the three territories and the Canadian aggregate. Fatalities and injuries are counts of people. The geographic table gives rates per 100,000 residents, per billion vehicle-kilometres travelled and per 100,000 licensed drivers. Vehicle-kilometres are model estimates. National casualty counts are read separately from the corresponding report’s collisions and casualties table. Provincial counts are never inferred from rounded rates.

Each year uses its own report, which preserves the version in which its geographic rates appeared. Later annual reports may revise earlier totals. Year-specific limitations appear on each result, including estimates in New Brunswick, preliminary Ontario and Alberta figures where indicated, and Manitoba reporting changes. The annual reports provide full definitions and Crown copyright information. This independently produced comparison links back to each source. Selections stay in the browser.

Select a year in the chart to update the comparison, source link, reporting notes and shareable URL. The year chart and jurisdiction table each scale from zero to the largest available rate in that view. A dash in the chart means the rate is unavailable. Each place’s history links directly to its six measures.

## Expand or customize

The collector discovers releases from the Transport Canada road statistics directory and continues checking archived source URLs that rotate off the directory. Edit the column mappings and place aliases in `scripts/refresh.py` if Transport Canada changes its report schema. New annual editions are discovered without changing the builder. Schema or download failure stops publication and preserves the prior edition.

The `refresh.yml` workflow checks on the first of each month at 14:43 UTC. It accepts manual and watchdog dispatch without inputs, validates every release, commits changed data as the Actions bot and dispatches `pages.yml` to publish. The weekly schedule guard can re-enable the collector after repository inactivity. A successful ordinary push builds the committed edition.

To refresh, install `scripts/requirements.txt` and run `python3 scripts/refresh.py`. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests` and `python3 scripts/build.py`. The static output includes `places/`, one source-linked history per jurisdiction and a child sitemap. Browser checks require Playwright and Chromium as configured in CI.
