# Check the XLSX version you are about to commit

[Deutsch](DE.md) · [Try the two workbooks in a browser](https://www.dasta-gmbh.de/en/insights/excel-inspector/)

A colleague stages a workbook, spots an internal note and saves a cleaned version. The next commit can **still contain the original note**. Git stores the staged snapshot separately. The check below reads the blobs identified by the index and reports counts without listing workbook names, sheet names or cell contents.

## Reproduce the mismatch

Use Python 3.10–3.14 and Git. The commands below use a POSIX shell in the `examples/staged-xlsx` directory of this repository. Start with a trusted checkout. Install dependencies once into a separate virtual environment. The two wheels are versioned and pinned by SHA-256. No hook is installed by these commands.

```sh
LAB="$(pwd -P)" &&
WORK="$(mktemp -d)" &&
test -n "$WORK" && test -d "$WORK" &&
python3 -m venv "$WORK/venv" &&
PY="$WORK/venv/bin/python" &&
"$PY" -m pip install --only-binary=:all: --require-hashes -r "$LAB/requirements.txt" &&
git init -q "$WORK/demo" &&
cd "$WORK/demo" &&
cp "$LAB/../example.xlsx" release.xlsx &&
git add -- release.xlsx &&
cp "$LAB/../values.xlsx" release.xlsx &&
"$PY" -I "$LAB/staged_xlsx.py"
```

The check intentionally exits with code **1**. The first file is still staged. It has one very hidden sheet, one hidden row, one hidden column range and one classic cell note. The second fixture is a separate, values-only workbook for the counterexample. No files have been committed.

```sh
test -n "${WORK:-}" &&
cd "$WORK/demo" &&
test -d .git && test -f release.xlsx &&
git add -- release.xlsx &&
"$PY" -I "$LAB/staged_xlsx.py" --json &&
"$PY" -I "$LAB/test_staged_xlsx.py"
```

The second check returns 0 with `status=clear`. Try the opposite experiment by replacing only the working copy with the first file again. The staged version still has no findings. The tests use disposable local repositories.

## Interpret the result

| Exit | JSON status | Meaning |
|---|---|---|
| 0 | none | No staged change in scope. No workbook was checked. |
| 0 | clear | No findings for these four specific checks. |
| 1 | review | Review the staged workbooks before committing. |
| 2 | incomplete | At least one check could not finish. Counts from completed checks are retained. |

`--lang de` changes the console text. `--json` emits one aggregate object. The tool reports the number of hidden column **ranges**, not the number of individual columns. It only inspects the index. It does not modify, unstage, redact, push or certify a file. If multiple files were staged, review their staged versions separately. Never treat missing findings as approval to share.

**Which snapshot counts?** A direct run sees the index at that moment. With `git commit -a` or `git commit --only`, Git may build a different index for the commit. A hook invoked by Git checks the index passed to it for that particular commit.

## Optional Git hook for the demo

The [shell example](pre-commit.direct) uses the virtual environment prepared above. Run this once in the disposable demo repository only. The hook setting applies to a single commit attempt. Used elsewhere, it would replace the normal hooks for that invocation.

```sh
(
  set -eu
  cd "$WORK/demo"
  test ! -e "$WORK/local-hooks"
  mkdir -m 700 "$WORK/local-hooks"
  cp "$LAB/staged_xlsx.py" "$WORK/local-hooks/"
  cp "$LAB/pre-commit.direct" "$WORK/local-hooks/pre-commit"
  chmod 700 "$WORK/local-hooks/pre-commit"
  cp "$LAB/../example.xlsx" release.xlsx
  git add -- release.xlsx
  cp "$LAB/../values.xlsx" release.xlsx
  git -c core.hooksPath="$WORK/local-hooks" \
    -c user.name=Example -c user.email=demo@example.invalid \
    -c commit.gpgSign=false commit -m "Review staged version"
)
```

Expect “Manual review required” and a rejected commit. The old workbook stays staged. This hook needs no patch of unstaged edits. Git itself has already saved the staged file as an object. Use only the bundled sample data for this experiment.

## Optional integration with pre-commit

**Local copies matter.** If the working copy contains unstaged changes, the framework can leave patches with file names and binary workbook changes in its local cache. We reproduced this with pre-commit 4.7.0. Review access and retention before enabling the framework. The direct command and the shell hook above work without it.

[Example configuration](pre-commit.example.yaml) for a trusted repository, tested with pre-commit 4.7.0. Copy `staged_xlsx.py` to `tools/staged-xlsx/staged_xlsx.py` and merge the single local repo entry into your existing `.pre-commit-config.yaml`. Keep your existing hooks. Use `pre-commit validate-config` and `pre-commit run staged-xlsx` to try it. To activate the framework on commits, follow your team's [installation policy](https://pre-commit.com/#install). The framework creates an environment and may download packages at setup. Do not install hooks from an untrusted repository.

`pass_filenames: false` and `always_run: true` keep file selection inside the index reader. A file can be absent on disk and still be staged. Even with `pre-commit run --all-files`, this program sees only staged changes. It is not a scanner for committed history or a clean CI checkout. A user can skip local hooks, so they cannot enforce organization-wide policy.

## Scope and limits

* The script asks [Git for the staged diff](https://git-scm.com/docs/git-diff), reads the full object IDs, checks each [blob size](https://git-scm.com/docs/git-cat-file) before reading it, and passes the bytes to [dasta-excel-inspector 0.1.0](https://pypi.org/project/dasta-excel-inspector/0.1.0/). It runs Git with automatic object fetching disabled. No workbook is sent to DASTA. Run on a trusted local repository and avoid changing the index during a check.
* Added or changed regular files whose **new** name ends in `.xlsx`, case-insensitive. Renames into scope count. Deletions, renames out of scope, untracked work and intent-to-add entries are skipped. Unmerged XLSX entries, symlinks, LFS pointers, unavailable objects and unrecognized workbooks require manual inspection.
* Up to 64 candidates, 10 MiB per file and 40 MiB of staged XLSX bytes per invocation. Additional per-workbook library limits apply, including 32 MiB expanded total and 100 sheets. Use smaller batches when a limit is exceeded.
* Conventional unencrypted transitional OOXML worksheets. Checks explicit hidden sheet, row and column flags and classic notes. Does not detect all personal information, formulas, format tricks, embedded objects, links, modern threaded comments, macros, document properties or renamed file types. Not designed to handle untrusted input without separate resource controls.

## Credits

DASTA GmbH · Code under [Apache 2.0](../../LICENSE). OpenAI Codex assisted with development, documentation and tests. The two unmodified [synthetic examples](https://github.com/DASTA-GmbH/excel-inspector/tree/main/examples) are by DASTA GmbH, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party software is installed separately. No affiliation with Git, pre-commit or Microsoft.
