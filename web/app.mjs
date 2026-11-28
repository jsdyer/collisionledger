import { metrics, rate, selectReport, slug } from './model.mjs';

const $ = id => document.getElementById(id);
const reports = JSON.parse($('reports').textContent);
function render(params) {
  const {report, place, index} = selectReport(reports, params);
  $('year').value = report.year;
  $('place').value = slug(place);
  $('measure').value = metrics[index][0];
  $('result-title').textContent = place + ' · ' + report.year;
  $('unit').textContent = metrics[index][1];
  $('amount').textContent = rate(report.rates[place][index]);
  $('place-name').textContent = place;
  $('national').textContent = rate(report.rates.Canada[index]);
  $('baseline').hidden = place === 'Canada';
  $('qualifier').textContent = report.notes[place] || '';
  $('official').href = report.url;
  $('official').textContent = report.year + ' Transport Canada report';
  $('profile').href = './places/' + slug(place) + '/';
  $('table-unit').textContent = metrics[index][1] + ' · ' + report.year;
  const [,, fatalities,, injuries] = report.counts;
  $('count-context').textContent = `In ${report.year}, Transport Canada reported ${fatalities.toLocaleString('en-CA')} people killed and ${injuries.toLocaleString('en-CA')} injured across Canada.`;
  const body = $('place-rows');
  body.replaceChildren();
  for (const [name, series] of Object.entries(report.rates)) {
    const row = body.insertRow();
    const heading = document.createElement('th');
    heading.scope = 'row';
    const link = document.createElement('a');
    link.textContent = name;
    link.href = './places/' + slug(name) + '/';
    heading.append(link);
    row.append(heading);
    row.insertCell().textContent = rate(series[index]);
  }
}
$('filters').hidden = false;
render(new URLSearchParams(location.search));
$('filters').addEventListener('change', () => {
  const url = new URL(location.href);
  for (const key of ['place','year','measure']) url.searchParams.set(key, $(key).value);
  history.replaceState(null, '', url);
  render(url.searchParams);
});
