# DASTA XLSX Inspector for Calc

[Deutsch](DE.md) · Version 0.1.0 for Linux

**What is still in the saved order?** The first sample workbook contains a trial item in a hidden row and a reminder to check the packing unit in cell B2. Compare two fictional orders to see which locations the inspector flags.

[Download the unsigned OXT and sample workbooks](https://www.dasta-gmbh.de/en/insights/excel-inspector/#calc) or [build it from source](#build-the-extension).

## Set up the extension

Tested on Debian 13 (Linux) with LibreOffice Calc 26.8.3.1 and Python UNO (`python3-uno`). Use a separate LibreOffice test profile. Keep the existing security and macro settings.

Start with a fresh test profile on Linux. Save your work and close any other LibreOffice windows. Run these commands in a terminal and keep it open for the second launch.

```sh
PROFILE="$(mktemp -d /tmp/dasta-calc.XXXXXXXX)" &&
  libreoffice "-env:UserInstallation=file://$PROFILE" --calc
```

1. Save unchanged copies of [example.xlsx](../examples/example.xlsx) and [values.xlsx](../examples/values.xlsx) on your computer.
2. In Calc, choose **Tools → Extensions… → Add**. Install `dasta-calc-xlsx-0.1.0.oxt` for the current user.
3. After adding the extension, close all windows of the test profile. If asked to restart, choose to restart later. Launch Calc again from the same terminal. Both workbooks can stay closed.

```sh
test -n "$PROFILE" && test -d "$PROFILE" &&
  libreoffice "-env:UserInstallation=file://$PROFILE" --calc
```

The variable `PROFILE` points to the temporary exercise directory. Use the second command again for each subsequent launch of that profile. A normal application shortcut can open a different profile.

## Compare the two orders

Choose **Tools → Add-Ons → Check saved XLSX…** and select `example.xlsx` in the file picker. The inspector reads the local file you select. **Unsaved edits in Calc are excluded.**

The “Review before sharing” dialog should show **2 sheets checked and 4 findings**. Sheet numbers start at 1 and include hidden sheets.

| Sheet | Finding | Location | What the sample contains |
| --- | --- | --- | --- |
| 1 | Hidden columns | `C:C` | Column C holds internal review entries. |
| 1 | Hidden row | `4` | The row contains “Trial part” with a quantity of 7. |
| 1 | Cell note | `B2` | The note asks the reviewer to check the packing unit. |
| 2 | Hidden sheet | `veryHidden` | The workbook stores the “Draft” sheet with this visibility setting. |

The last column explains the sample data. The dialog shows the locations. Click **OK**, run the same command again and select `values.xlsx`. Expect **1 sheet checked and 0 findings**, with the message “No findings for these four checks”.

## Interpret the result

- The inspector supports up to 100 sheets and 5,000 findings. The workbook can contain up to 1,024 parts, up to 8 MiB each and 32 MiB total after decompression. Modern threaded comments are unsupported.
- “Check incomplete” means you have no usable result. Check that the selected file is a readable local XLSX workbook no larger than 10 MiB. Cancelling the file picker closes it without a report.
- The dialog lists up to eight locations and gives a count of additional findings. The checks cover hidden sheets, rows, column ranges and classic cell notes. The inspector does not remove any content.
- Even with zero findings, review visible values, formulas and document properties. The report does not grant approval to share the workbook.

To uninstall, open **Tools → Extensions…**, select **DASTA XLSX Inspector for Calc**, remove it and restart LibreOffice with the test profile.

## Source and build

Both unmodified [synthetic orders](https://github.com/DASTA-GmbH/excel-inspector/tree/main/examples) are by DASTA GmbH, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The unsigned OXT includes the source code, bundled libraries and their license texts. OpenAI Codex assisted with development, testing and documentation. This extension is independent of LibreOffice.

## Build the extension

Run the commands from the root of the repository checkout with Python 3.10 or later and pip. The final step also requires LibreOffice Python UNO for the system interpreter. Only the first command downloads files. Choose a new path for the OXT.

```sh
python3 -m pip download --only-binary=:all: --no-deps --dest wheels \
  dasta-excel-inspector==0.1.0 defusedxml==0.7.1
python3 calc/build.py --wheels wheels --output dasta-calc-xlsx-0.1.0.oxt
/usr/bin/python3 calc/check.py --wheels wheels
```

[build.py](build.py) checks both wheels against pinned SHA-256 digests and builds offline. [check.py](check.py) builds two temporary packages and tests both saved workbooks, file restrictions and reports. To test the actual menu, follow the exercise above.

The [Calc integration](source/Inspector.py) and the inspector core use [Apache-2.0](../LICENSE). The core uses a relative import for the bundled defusedxml 0.7.1. The OXT contains its unmodified Python modules and license.
