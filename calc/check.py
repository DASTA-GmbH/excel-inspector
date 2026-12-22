# SPDX-License-Identifier: Apache-2.0
"""Exercise the packaged extension on Linux with the system's Python UNO."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from build import build, ROOT


def refused(inspect, url):
    try:
        inspect(url)
    except (ValueError, OSError):
        return
    raise AssertionError(f"Unexpectedly accepted {url}")


def check(folder, wheels):
    first, second = folder / "first.oxt", folder / "second.oxt"
    build(wheels, first)
    build(wheels, second)
    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as bundle:
        assert bundle.testzip() is None
        bundle.extractall(folder)
    sys.path[0:0] = [str(folder), str(folder / "pythonpath")]
    from Inspector import inspect_url, report, TEXT

    samples = ROOT.parent / "examples"
    original = (samples / "example.xlsx").read_bytes()
    example = folder / "Übung #1.XLSX"
    example.write_bytes(original)
    result = inspect_url(example.as_uri())
    assert example.read_bytes() == original
    assert result["sheets"] == 2 and len(result["findings"]) == 4
    control = inspect_url((samples / "values.xlsx").as_uri())
    assert control["sheets"] == 1 and not control["findings"]
    for language, labels in TEXT.items():
        dialog = report(result, labels)
        assert all(term in dialog for term in ("B2", "C:C", "veryHidden"))
        assert all(term not in dialog for term in ("Draft", "Trial part", "Übung"))
        assert labels["none"] in report(control, labels)
        extended = report(dict(result, findings=result["findings"] * 4), labels)
        assert f'{labels["count"]} · 16' in extended
        assert f'{labels["limit"]} · 8' in extended
        assert extended.count("veryHidden") == 2
        print("PASS", language, "four findings, control and eight-location limit")

    (folder / "link.xlsx").symlink_to(example)
    (folder / "folder.xlsx").mkdir()
    os.mkfifo(folder / "pipe.xlsx")
    (folder / "renamed.xlsm").write_bytes(original)
    (folder / "empty.xlsx").touch()
    with (folder / "large.xlsx").open("wb") as stream:
        stream.truncate(10 * 1024 * 1024 + 1)
    for name in ("link.xlsx", "folder.xlsx", "pipe.xlsx", "renamed.xlsm",
                 "empty.xlsx", "large.xlsx", "missing.xlsx"):
        refused(inspect_url, (folder / name).as_uri())

    with patch("os.open", side_effect=AssertionError("unexpected file access")):
        for url in ("https://example.invalid/a.xlsx", "file://other/tmp/path.xlsx",
                    "file:////other/path.xlsx", example.as_uri() + "?query",
                    example.as_uri() + "#fragment"):
            refused(inspect_url, url)
    print("PASS local file and URL restrictions")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run checks without Python optimization")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wheels", type=Path, required=True)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as work:
        check(Path(work), args.wheels)
