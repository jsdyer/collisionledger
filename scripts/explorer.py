"""Build source-linked province and territory road casualty histories."""
from html import escape as e
import json
from urllib.parse import urlencode

INDEX = "https://tc.canada.ca/en/road-transportation/statistics-data"
TERMS = "https://www.canada.ca/en/transparency/terms.html"
UNITS = ["per 100,000 residents", "per billion vehicle-kilometres", "per 100,000 licensed drivers"]
MEASURES = [(label.lower() + "-" + key, label, units, index * 2 + int(label == "Injuries"))
            for index, (key, units) in enumerate(zip(("population", "distance", "drivers"), UNITS))
            for label in ("Fatalities", "Injuries")]


def slug(name):
    return name.lower().replace(" ", "-")


def value(amount):
    return "Unavailable" if amount is None else f"{amount:,.1f}"


def source(year):
    return f'<a href="{e(year["url"])}">{year["year"]} Transport Canada report</a>'


def place_list(places, prefix):
    items = [f'<li><a href="{prefix}{slug(p)}/">{e(p)}</a></li>' for p in sorted(places)]
    return '<ul class="listing">' + ''.join(items) + '</ul>'


def history_table(years, place, key=0):
    body = []
    for y in years:
        body.append(f'<tr><th scope="row">{y["year"]}</th><td>{value(y["rates"][place][key])}</td>'
                    f'<td>{value(y["rates"]["Canada"][key])}</td><td>{source(y)}</td></tr>')
    return (f'<div class="tabwrap"><table><thead><tr><th>Year</th><th>{e(place)}</th><th>Canada</th>'
            '<th>Source</th></tr></thead><tbody>' + ''.join(body) + '</tbody></table></div>')


def report_notes(years):
    notes = []
    for y in years:
        note = '; '.join(f'{place}: {text}' for place, text in sorted(y["notes"].items()))
        if note:
            notes.append(f'<li>{source(y)}. {e(note)}</li>')
    return '<ul class="compact">' + ''.join(notes) + '</ul>'


def pages(directory):
    years = json.loads((directory / "years.json").read_text())
    edition = json.loads((directory / "edition.json").read_text())
    latest = years[0]
    places = list(latest["rates"])
    if edition["count"] != sum(len(y["rates"]) for y in years) or (edition["start"], edition["end"]) != (years[-1]["year"], latest["year"]):
        raise ValueError("Edition and annual observations disagree")
    name = "Canada"
    year = latest["year"]
    coverage = f'{years[-1]["year"]}–{year}'
    trust = '<p class="commitments" data-coolcode-commitments><small>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></small></p>'
    methods = (f'<section id="methods"><h2>Reading these rates</h2><p>Fatalities count people who died within 30 days of a reported road collision. '
               'Injuries range from minor to serious. A single crash can injure several people. '
               'The population rate compares casualty burden across communities. The distance rate uses estimated '
               'vehicle-kilometres travelled. The driver rate uses the number of licensed drivers as its denominator, '
               'and includes casualties among passengers and pedestrians.</p>'
               '<p>Small populations can produce large swings between years. Reporting practices differ across jurisdictions. '
               'Treat the national rate as the value published by Transport Canada for Canada as a whole.</p>'
               f'<p>Each year uses the figures in that year’s report. Later reports can revise earlier national totals. '
               f'Sources checked {edition["retrieved"]}. <a href="{INDEX}">Transport Canada’s statistics directory</a> · '
               f'<a href="{TERMS}">Terms and conditions</a> · <a href="/crossingrecord/">Explore Langley intersection crash counts</a>.</p>'
               '<p class="note">Selections stay in your browser. Only following a source link opens an external site.</p></section>')
    opts = ''.join(f'<option value="{slug(p)}">{e(p)}</option>' for p in places)
    dates = ''.join(f'<option>{y["year"]}</option>' for y in years)
    metrics = ''.join(f'<option value="{key}">{label} {units}</option>' for key, label, units, _ in MEASURES)
    hero = (f'<section id="compare"><h2 class="sr">Choose a place and a measure</h2><div class="controls" id="filters" hidden>'
            f'<label>Province or territory<select id="place" aria-label="Province or territory">{opts}</select></label>'
            f'<label>Year<select id="year" aria-label="Year">{dates}</select></label>'
            f'<label>Compare by<select id="measure" aria-label="Compare by">{metrics}</select></label></div>'
            f'<div class="readout"><div class="hero" aria-live="polite"><h2 id="result-title">{name} · {year}</h2><p id="unit">Fatalities {UNITS[0]}</p>'
            f'<div class="stats"><div class="stat"><strong id="amount">{value(latest["rates"][name][0])}</strong>'
            '<span id="place-name">Canada</span></div><div class="stat" id="baseline" hidden><strong id="national"></strong>'
            '<span>Canada overall</span></div></div><p id="qualifier"></p>'
            f'<p class="sources"><a id="official" href="{e(latest["url"])}">{year} Transport Canada report</a>'
            '<a id="profile" href="./places/canada/">All measures for this place</a></p></div>'
            '<div id="trend" hidden><h2 id="trend-heading"></h2><p id="trend-unit"></p>'
            '<div id="years" role="group" aria-labelledby="trend-heading" aria-describedby="trend-unit"></div>'
            '<p class="note">Select a year for its report and notes. <a id="to-table" href="#table-heading">Compare all places ↓</a></p>'
            '<p class="note" id="gaps" hidden>A dash means the rate is unavailable.</p></div></div>'
            f'<p id="count-context">In {year}, Transport Canada reported {latest["counts"][2]:,} people killed '
            f'and {latest["counts"][4]:,} injured across Canada.</p></section>')
    ranking = []
    for place, rates in latest["rates"].items():
        ranking.append(f'<tr><th scope="row"><a href="./places/{slug(place)}/">{e(place)}</a></th><td>{value(rates[0])}</td></tr>')
    summary = ('<section class="summary"><h2 id="table-heading">Compare all places</h2>'
               f'<p id="table-unit">Fatalities {UNITS[0]} · {year}</p>'
               '<p class="note">Small populations can produce large swings. Reporting practices differ by jurisdiction.</p>'
               '<div class="tabwrap"><table><thead><tr><th>Jurisdiction</th>'
               '<th>Published rate</th></tr></thead><tbody id="place-rows">' + ''.join(ranking) +
               '</tbody></table></div><p><a href="./places/">Browse province and territory histories</a></p></section>')
    data = json.dumps(years, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    yield "", "Road casualties across Canada", "Canadian road fatality and injury rates by province", (
        f'Choose a province or territory to compare its reported road deaths and injuries with Canada, {coverage}.'), (
            hero + trust + '<div class="comparison">' + summary + methods + '</div>' + f'<script type="application/json" id="reports">{data}</script>')
    yield "places/", "Road casualty rates by province and territory", "Provincial road safety histories in Canada", (
        f'Explore six measures for each jurisdiction, drawn from Transport Canada’s {coverage} annual reports.'), (
            '<section><h2>Choose a jurisdiction</h2>' + place_list(places,"./") + '</section>' + trust
            + f'<section><h2>Notes by reporting year</h2>{report_notes(years)}</section>' + methods)
    for place in places:
        component = slug(place)
        measure = value(latest["rates"][place][0])
        if place == "Canada":
            stat_context = f'The {year} report recorded {latest["counts"][2]:,} people killed and {latest["counts"][4]:,} injured nationally.'
        else:
            stat_context = f'The corresponding national figure was {value(latest["rates"]["Canada"][0])} fatalities {UNITS[0]}.'
        query = "?" + urlencode({"place": component})
        history = []
        for key, label, units, i in MEASURES:
            if place == "Canada":
                rows = ''.join(f'<tr><th scope="row">{y["year"]}</th><td>{value(y["rates"][place][i])}</td><td>{source(y)}</td></tr>' for y in years)
                comparison = (f'<div class="tabwrap"><table><thead><tr><th>Year</th><th>Canada</th><th>Source</th></tr></thead>'
                              f'<tbody>{rows}</tbody></table></div>')
            else:
                comparison = history_table(years, place, i)
            history.append(f'<h3 id="{key}">{label} {units}</h3>{comparison}')
        jump = ''.join(f'<a href="#{key}">{label} {units}</a>' for key, label, units, _ in MEASURES)
        dated = [f'<li>{source(y)}. {e(y["notes"][place])}</li>' for y in years if place in y["notes"]]
        note_block = ('<section><h2>Reporting notes</h2><ul class="compact">' + ''.join(dated) + '</ul></section>') if dated else ''
        body = (f'<section class="hero"><h2>{year} · fatalities {UNITS[0]}</h2><div class="stat"><strong>{measure}</strong></div>'
                f'<p>{stat_context} {e(latest["notes"].get(place, ""))}</p><p>{source(latest)}</p>'
                f'<p><a href="../../{query}">Compare {e(place)} with other places</a> · <a href="../">All jurisdiction histories</a></p></section>'
                + trust + f'<section><h2>Annual rates</h2><nav class="measures" aria-label="Jump to a rate">{jump}</nav>' + ''.join(history) + '</section>' + note_block + methods)
        yield f"places/{component}/", f"Road deaths and injuries in {place}", f"{place} road fatality and injury rates", (
            f'See the {coverage} history for {place}, including rates per resident, distance travelled and licensed driver.'), body
