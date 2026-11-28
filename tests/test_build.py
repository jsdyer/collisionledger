import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build
from refresh import discover, parse_release, PLACES


class DataTests(unittest.TestCase):
    def test_discover_and_reject_different_host(self):
        name = "Canadian Motor Vehicle Traffic Collision Statistics: 2032"
        self.assertEqual(discover(f'<a href="/reports/2032">{name}</a>')["2032"], "https://tc.canada.ca/reports/2032")
        with self.assertRaises(ValueError):
            discover(f'<a href="https://example.org/">{name}</a>')

    def test_parse_checks_denominators_and_handles_missing_rates(self):
        codes = list(PLACES)
        rows = ''.join(f'<tr><td>{p}</td>' + '<td>2.0</td>' * 5 + '<td>..</td></tr>' for p in codes)
        header = ''.join(f'<th colspan="2">{s}</th>' for s in ("Per 100,000 population", "Per billion vehicle-kilometres", "Per 100,000 licensed drivers"))
        pair = '<th>Fatalities</th><th>Injuries</th>' * 3
        counts = '<table><caption>Collisions and casualties: 2000–2032</caption><thead><tr>' + ''.join(
            f'<th>{s}</th>' for s in ['Year','Fatal collisions','Injury collisions','Fatalities','Serious injuries','Total injuries']
        ) + '</tr></thead><tr><td>2032</td><td>5</td><td>10</td><td>8</td><td>15</td><td>24</td></tr></table>'
        doc = (f'<html><table><caption>Casualty rates: 2032</caption><thead><tr><th></th>{header}</tr><tr>{pair}</tr></thead><tbody>{rows}</tbody></table>' + counts + '</html>')
        report = parse_release('2032', 'https://tc.canada.ca/example', doc.encode())
        self.assertIsNone(report["rates"]["Nova Scotia"][-1])
        self.assertEqual(report["counts"][2], 8)
        with self.assertRaises(ValueError):
            parse_release('2032', '', doc.replace('billion', 'million').encode())

    def test_static_pages_and_observations(self):
        build()
        dist = ROOT / 'dist'
        years = json.loads((dist / 'data/years.json').read_text())
        locs = [n.text for n in ET.parse(dist / 'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(len(set(locs)), len(years[0]["rates"]) + 1)
        page = (dist / 'places/new-brunswick/index.html').read_text()
        for row in years:
            self.assertIn(row["url"], page)
        self.assertIn('../../?place=new-brunswick', page)
        self.assertIn('per billion vehicle-kilometres', page)
        self.assertIn('rel="canonical"', page)
