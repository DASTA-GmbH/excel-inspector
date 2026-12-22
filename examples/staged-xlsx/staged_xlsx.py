#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read changed XLSX blobs from the Git index. Report counts only."""
import argparse
from collections import Counter
import json
import os
import re
import subprocess
import sys

MAX_BYTES = 10 * 1024 * 1024
MAX_FILES = 64
MAX_TOTAL = 40 * 1024 * 1024
KINDS = ("sheet", "row", "columns", "note")
MESSAGES = {
    "en": {
        "none": "No staged XLSX changes",
        "clear": "No findings for the four checks",
        "review": "Manual review required",
        "incomplete": "Check incomplete",
        "summary": "Checked {checked} of {staged} | Review {review} | Incomplete {skipped}",
        "details": "Sheets {sheet} | Rows {row} | Column ranges {columns} | Notes {note}",
        "git": "Could not read the Git index. Check Git and the current repository.",
        "setup": "Check Python and the pinned dependencies.",
        "limit": "Too many staged workbooks. Use smaller batches.",
    },
    "de": {
        "none": "Keine vorgemerkten XLSX-Änderungen",
        "clear": "Kein Befund bei den vier Prüfungen",
        "review": "Manuelle Prüfung erforderlich",
        "incomplete": "Prüfung unvollständig",
        "summary": "Geprüft {checked} von {staged} | Manuell prüfen {review} | Unvollständig {skipped}",
        "details": "Blätter {sheet} | Zeilen {row} | Spaltenbereiche {columns} | Notizen {note}",
        "git": "Git-Index nicht lesbar. Bitte Git und das aktuelle Repository prüfen.",
        "setup": "Bitte Python und die festgelegten Paketversionen prüfen.",
        "limit": "Zu viele vorgemerkte Arbeitsmappen. Bitte in kleineren Gruppen prüfen.",
    },
}


class Incomplete(Exception):
    """No file names or document content in console errors."""


def git(*args):
    # Preserve GIT_INDEX_FILE, including temporary indexes used by git commit.
    env = os.environ.copy()
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
               GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="")
    cmd = ["git", "--no-pager", "-c", "core.fsmonitor=false", *args]
    try:
        return subprocess.run(cmd, check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                              env=env, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        raise Incomplete from None


def staged():
    # A rename becomes deletion + addition. Deletions have no new blob.
    raw = git("diff", "--cached", "--raw", "--no-abbrev", "-z", "--no-renames",
              "--no-relative", "--ignore-submodules=none", "--no-ext-diff",
              "--no-textconv", "--ita-invisible-in-index", "--diff-filter=ACMTU", "--")
    fields = raw.split(b"\x00")
    if fields.pop() or len(fields) % 2:
        raise Incomplete
    for i in range(0, len(fields), 2):
        meta, name = fields[i:i + 2]
        if not name.lower().endswith(b".xlsx"):
            continue
        parts = meta.split()
        if len(parts) != 5 or not parts[0].startswith(b":"):
            raise Incomplete
        _, mode, _, oid, status = parts
        if (mode not in (b"100644", b"100755") or status not in (b"A", b"M", b"T")
                or not re.fullmatch(rb"(?:[a-f0-9]{40}|[a-f0-9]{64})", oid)
                or not oid.strip(b"0")):
            yield None
        else:
            yield oid.decode("ascii")


def check():
    result = dict(staged=0, checked=0, review=0, skipped=0, findings=dict.fromkeys(KINDS, 0))
    try:
        ids = list(staged())
    except Incomplete:
        return {**result, "status": "incomplete", "problem": "git"}
    result["staged"] = len(ids)
    if not ids:
        return {**result, "status": "none"}
    if len(ids) > MAX_FILES:
        return {**result, "status": "incomplete", "skipped": len(ids), "problem": "limit"}
    try:
        from importlib.metadata import version
        from dasta_excel_inspector import inspect_xlsx
        if version("dasta-excel-inspector") != "0.1.0" or version("defusedxml") != "0.7.1":
            raise Incomplete
    except (ImportError, Incomplete, OSError):
        return {**result, "status": "incomplete", "skipped": len(ids), "problem": "setup"}
    total = 0
    for oid in ids:
        try:
            if oid is None:
                raise Incomplete
            size = int(git("cat-file", "-s", oid))
            if not 0 < size <= MAX_BYTES or total + size > MAX_TOTAL:
                raise Incomplete
            total += size
            data = git("cat-file", "blob", oid)
            if len(data) != size:
                raise Incomplete
            findings = inspect_xlsx(data)["findings"]
            local = Counter(x["kind"] for x in findings)
            if set(local).difference(KINDS):
                raise Incomplete
        except Exception:
            # Unsupported workbook, LFS pointer, unavailable blob or read error.
            # Do not repeat upstream exceptions. They may contain file details.
            result["skipped"] += 1
            continue
        result["checked"] += 1
        result["review"] += int(bool(findings))
        for kind in KINDS:
            result["findings"][kind] += local[kind]
    result["status"] = "incomplete" if result["skipped"] else "review" if result["review"] else "clear"
    return result


def display(result, language):
    msg = MESSAGES[language]
    print(msg[result["status"]])
    if result.get("problem"):
        print(msg[result["problem"]])
    if result["staged"]:
        print(msg["summary"].format(**result))
    if result["checked"]:
        print(msg["details"].format(**result["findings"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=MESSAGES.keys(), default="en")
    parser.add_argument("--json", action="store_true", help="print a single aggregate JSON record")
    args = parser.parse_args()
    result = check()
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        display(result, args.lang)
    return {"none": 0, "clear": 0, "review": 1, "incomplete": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
