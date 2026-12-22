# DASTA Excel Inspector for the browser

[Deutsch](https://github.com/DASTA-GmbH/excel-inspector/blob/main/browser/README.de.md) · [Try two workbooks](https://www.dasta-gmbh.de/en/insights/excel-inspector/)

Check a workbook before a user shares it. The module reads an XLSX in memory. It reports hidden worksheets, explicitly hidden rows and column ranges, and the addresses of classic cell notes. No dependencies at runtime. The module makes no requests, stores no files and evaluates no formulas.

## Use in a web app

Install from a checkout with `npm install ./browser` in the repository root or use `npm install /path/to/the-package.tgz` in your app. With an ES module bundler, pass the selected File to this function. For a native browser import, serve the included index.js locally and use its relative URL as the import source.

```js
import { inspect } from 'dasta-excel-inspector';

export async function review(file) {
  if (file.size > 10 * 1024 * 1024) return { status: 'too large' };
  try {
    const report = await inspect(await file.arrayBuffer());
    return { status: 'checked', ...report };
  } catch {
    return { status: 'not checked' };
  }
}
```

[example.xlsx](https://github.com/DASTA-GmbH/excel-inspector/blob/main/examples/example.xlsx) has two sheets. Its four findings are `columns C:C`, `row 4`, `note B2` and `sheet veryHidden`. Each object has a one-based `sheet` number, a `kind` and a string `location`. The control [values.xlsx](https://github.com/DASTA-GmbH/excel-inspector/blob/main/examples/values.xlsx) has one sheet and an empty findings array. Results omit cell values and note text.

## Limits

This ES module needs a browser with DOMParser, TextDecoder, Blob streams and DecompressionStream with deflate-raw support. Node.js is used only for development. Conventional unencrypted transitional OOXML workbooks only. Limits are 10 MiB input, 32 MiB expanded total, 8 MiB per entry, 1,024 entries, 100 sheets and 5,000 findings.

Treat an exception as an incomplete check. Macros, threaded comments or unsupported worksheet structures can stop inspection. Zero findings give no assurance about document metadata, formulas, text, formatting, objects, personal data or suitability for disclosure. Keep the final decision with the person sharing the file.

## Test from the source checkout

In the browser directory run `npm ci --ignore-scripts`, `npx playwright install chromium` and `npm test`. The test uses the two synthetic workbooks from the examples directory and checks malformed and oversized inputs without a network connection. The test runner also accepts CHROMIUM_PATH.

© 2026 DASTA GmbH · [Apache 2.0](https://github.com/DASTA-GmbH/excel-inspector/blob/main/browser/LICENSE). AI-assisted implementation. Excel is a Microsoft product. This independent project has no affiliation with Microsoft.
