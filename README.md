# Excel Inspector

**Python distribution** · `dasta-excel-inspector` for Python 3.10 or later. [Source files and examples](https://github.com/DASTA-GmbH/excel-inspector) · [Tested GitHub release](https://github.com/DASTA-GmbH/excel-inspector/releases/tag/v0.1.0). Run the repository commands below from a checkout.

[Deutsch](https://github.com/DASTA-GmbH/excel-inspector/blob/main/README.de.md) · [Local browser tool](https://www.dasta-gmbh.de/en/insights/excel-inspector/) · [Releases](https://github.com/DASTA-GmbH/excel-inspector/releases)

Before sharing a workbook, check what a recipient might uncover. This read-only tool reports worksheets marked hidden or veryHidden, column ranges and rows marked hidden, and the coordinates of classic cell notes. The report uses one-based sheet positions in workbook order, including hidden sheets. It omits filenames, sheet titles, cell contents and note text.

## LibreOffice Calc

[Check saved XLSX files from the Calc menu](https://github.com/DASTA-GmbH/excel-inspector/blob/main/calc/README.md). The Linux guide covers installation with Python UNO, four findings and a control workbook.

## Two-minute exercise

1. Open [the example](https://github.com/DASTA-GmbH/excel-inspector/blob/main/examples/example.xlsx) in the inspector. It contains a note at B2, a hidden column C, a hidden row 4 and a veryHidden second worksheet.
2. Compare [the control](https://github.com/DASTA-GmbH/excel-inspector/blob/main/examples/values.xlsx). It has a single worksheet with the selected values and no findings for these checks.
3. Before sending a real workbook, check a copy against the intended disclosure. Zero findings do not establish that it is safe to share.

## Browser

For the browser ES module, TypeScript declarations and integration tests, see the [browser package](https://github.com/DASTA-GmbH/excel-inspector/tree/main/browser).

Open web/index.html from this repository in a current browser with DecompressionStream support for deflate-raw, or serve the files on localhost.

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory web
```

Open http://127.0.0.1:8765/ and try both embedded examples. Inspection runs locally in the browser. The browser code has no network requests, analytics or storage. It never follows workbook links or evaluates formulas. The standalone app includes an offline copy of both examples. To integrate the JavaScript, load web/inspector.js and call the following in a browser with a selected File.

```js
const result = await window.DastaExcelInspector.inspect(await file.arrayBuffer());
```

## Python 3.10 or later

In the repository root, install in a virtual environment. The runtime dependency is defusedxml. A wheel is also available from GitHub Releases.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/dasta-excel-inspector examples/example.xlsx
.venv/bin/python -m unittest discover -s tests
```

```python
from dasta_excel_inspector import inspect_xlsx, UnsupportedWorkbook

try:
    result = inspect_xlsx("examples/example.xlsx")  # also accepts bytes
except UnsupportedWorkbook:
    print("Manual review needed")
else:
    print(result["sheets"], len(result["findings"]))  # 2 4
```

The CLI prints a JSON object with sheets and findings, or exits with status 2 when inspection is incomplete. Each finding includes sheet, kind and location. A column range is one finding. The browser displays the first 100 and reports the total. The Python and JavaScript implementations use the same four categories.

## Scope

Conventional unencrypted XLSX files with transitional OOXML namespaces and standard worksheets only. The limits are 10 MiB input, 32 MiB expanded total, 8 MiB per part, 1,024 archive entries, 100 sheets and 5,000 findings. Modern threaded comments, macros, chart sheets and unsupported containers can cause an incomplete inspection. This is a targeted structural check. Zero-width or formatted text, named ranges, formulas, embedded objects, print settings, metadata and personal information inside values are outside its scope. It cannot certify, repair or redact a document. Keep normal resource limits in place when processing files from other people.

To regenerate the examples in a development environment with openpyxl, run tests/generate.py and tests/web_assets.py. tests/translate.py builds the German standalone interface. Browser and Python checks were exercised on both files.

## Credits

DASTA GmbH. AI-assisted implementation and synthetic examples. Code under [Apache 2.0](https://github.com/DASTA-GmbH/excel-inspector/blob/main/LICENSE). The two synthetic workbooks and their embedded copies are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Excel is a Microsoft product. This project is independent.
