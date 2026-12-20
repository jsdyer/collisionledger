export const metrics = [
  ['fatalities-population', 'Fatalities per 100,000 residents'],
  ['injuries-population', 'Injuries per 100,000 residents'],
  ['fatalities-distance', 'Fatalities per billion vehicle-kilometres'],
  ['injuries-distance', 'Injuries per billion vehicle-kilometres'],
  ['fatalities-drivers', 'Fatalities per 100,000 licensed drivers'],
  ['injuries-drivers', 'Injuries per 100,000 licensed drivers'],
];
export const slug = place => place.toLowerCase().replaceAll(' ', '-');
export const rate = number => number == null ? 'Unavailable'
  : number.toLocaleString('en-CA', {minimumFractionDigits:1, maximumFractionDigits:1});
export function selectReport(reports, params) {
  const report = reports.find(row => row.year === params.get('year')) || reports[0];
  const place = Object.keys(report.rates).find(p => slug(p) === params.get('place')) || 'Canada';
  const index = Math.max(0, metrics.findIndex(([key]) => params.get('measure') === key));
  return {report, place, index};
}

// Use a common zero baseline within each chart. Missing rates have no mark.
export function barScale(values) {
  const peak = Math.max(0, ...values.filter(Number.isFinite));
  return value => Number.isFinite(value) ? (peak ? value / peak * 100 : 0) : null;
}
