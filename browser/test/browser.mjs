// SPDX-License-Identifier: Apache-2.0
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { chromium } from 'playwright';

const source = await readFile(new URL('../index.js', import.meta.url), 'utf8');
const samples = await Promise.all(['example', 'values'].map(async name =>
  (await readFile(new URL('../../examples/' + name + '.xlsx', import.meta.url))).toString('base64')));
const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
try {
  const page = await browser.newPage();
  const requests = [];
  await page.route('**/*', route => {
    requests.push(new URL(route.request().url()).origin);
    return route.abort();
  });
  const result = await page.evaluate(async ({source, samples}) => {
    const url = URL.createObjectURL(new Blob([source], {type:'text/javascript'}));
    const {inspect} = await import(url);
    URL.revokeObjectURL(url);
    const reports = await Promise.all(samples.map(s =>
      inspect(Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer)));
    let rejected = 0;
    for (const input of [new ArrayBuffer(3), new ArrayBuffer(10 * 1024 * 1024 + 1)]) {
      try { await inspect(input); }
      catch (err) { if (err.message === 'Unsupported or incomplete XLSX') rejected++; }
    }
    return {reports, rejected};
  }, {source, samples});
  assert.equal(result.reports[0].sheets, 2);
  assert.deepEqual(result.reports[0].findings, [
    {sheet:1,kind:'columns',location:'C:C'},
    {sheet:1,kind:'row',location:'4'},
    {sheet:1,kind:'note',location:'B2'},
    {sheet:2,kind:'sheet',location:'veryHidden'}
  ]);
  assert.deepEqual(result.reports[1], {sheets:1,findings:[]});
  assert.equal(result.rejected, 2);
  assert.deepEqual(requests, []);
  console.log('Both workbooks, malformed and oversized input passed. No HTTP requests.');
} finally {
  await browser.close();
}
