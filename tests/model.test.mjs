import test from 'node:test';
import assert from 'node:assert/strict';
import {barScale,rate,selectReport} from '../web/model.mjs';
test('reads shared selections and shows missing data separately from zero', () => {
  const reports=[{year:'2026',rates:{Canada:[],Nunavut:[]}},{year:'2025',rates:{Canada:[],Nunavut:[]}}];
  const chosen=selectReport(reports,new URLSearchParams('year=2025&place=nunavut&measure=injuries-distance'));
  assert.equal(chosen.index,3);
  assert.equal(chosen.report.year,'2025');
  assert.equal(chosen.place,'Nunavut');
  assert.equal(selectReport(reports,new URLSearchParams('year=no&place=no')).place,'Canada');
  assert.equal(rate(null),'Unavailable');
  assert.equal(rate(0),'0.0');
});

test('charts preserve zeros, decimal values and gaps on a shared scale', () => {
  const scale = barScale([null, 2.25, 0, 4.5]);
  assert.equal(scale(2.25), 50);
  assert.equal(scale(4.5), 100);
  assert.equal(scale(null), null);
  assert.equal(scale(undefined), null);
  assert.equal(barScale([null, 0])(0), 0);
});
