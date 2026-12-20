import { barScale, metrics, rate, selectReport, slug } from './model.mjs';

const $ = id => document.getElementById(id);
const reports = JSON.parse($('reports').textContent);
const labels = ['place','measure'].map(id => {
  const select = $(id);
  const wrap = document.createElement('span');
  const text = document.createElement('span');
  text.setAttribute('aria-hidden', 'true');
  wrap.className = 'wrapped';
  select.replaceWith(wrap);
  wrap.append(text, select);
  return {text, select};
});

// Keep each button alive across selections so keyboard focus stays put.
const annual = [...reports].reverse().map(row => {
  const control = document.createElement('button');
  control.type = 'button';
  const reading = document.createElement('span');
  const year = document.createElement('span');
  year.textContent = row.year;
  control.append(reading, year);
  $('years').append(control);
  control.addEventListener('click', () => {
    $('year').value = row.year;
    update();
  });
  return {row, control, reading};
});

function plot(place, index, year) {
  const values = annual.map(({row}) => row.rates[place]?.[index]);
  const scale = barScale(values);
  $('gaps').hidden = values.every(Number.isFinite);
  $('trend-heading').textContent = place + ' by year';
  $('trend-unit').textContent = metrics[index][1];
  for (const {row, control, reading} of annual) {
    const value = row.rates[place]?.[index];
    control.setAttribute('aria-pressed', row.year === year);
    control.setAttribute('aria-label', row.year + ' · ' + rate(value));
    control.style.setProperty('--size', (scale(value) ?? 0) + '%');
    reading.textContent = value == null ? '—' : rate(value);
    control.title = row.year + ' · ' + rate(value) + ' · ' + metrics[index][1];
  }
  $('trend').hidden = false;
  const years = $('years');
  const active = years.querySelector('[aria-pressed=true]');
  if (years.scrollWidth > years.clientWidth) {
    years.scrollLeft = active.offsetLeft - (years.clientWidth - active.offsetWidth) / 2;
  }
}

function render(params) {
  const {report, place, index} = selectReport(reports, params);
  $('year').value = report.year;
  $('place').value = slug(place);
  $('measure').value = metrics[index][0];
  for (const {text, select} of labels) text.textContent = select.selectedOptions[0].textContent;
  $('result-title').textContent = place + ' · ' + report.year;
  $('unit').textContent = metrics[index][1];
  $('amount').textContent = rate(report.rates[place][index]);
  $('amount').classList.toggle('missing', report.rates[place][index] == null);
  $('national').classList.toggle('missing', report.rates.Canada[index] == null);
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
  plot(place, index, report.year);
  const scale = barScale(Object.values(report.rates).map(series => series[index]));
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
    const cell = row.insertCell();
    const width = scale(series[index]);
    if (name === place) row.className = 'current';
    const display = document.createElement('div');
    display.className = 'comparison-rate';
    if (width != null) {
      const bar = document.createElement('span');
      bar.style.setProperty('--size', width + '%');
      display.append(bar);
    }
    display.append(rate(series[index]));
    cell.append(display);
  }
}
$('filters').hidden = false;
render(new URLSearchParams(location.search));
function update() {
  const url = new URL(location.href);
  for (const key of ['place','year','measure']) url.searchParams.set(key, $(key).value);
  history.replaceState(null, '', url);
  render(url.searchParams);
}
$('filters').addEventListener('change', update);
