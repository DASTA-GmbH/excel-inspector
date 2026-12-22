# SPDX-License-Identifier: Apache-2.0
"""Only creates disposable repositories in a temporary directory."""
from pathlib import Path
import json
import os
import subprocess as sp
import sys
import tempfile
import unittest

HOME = Path(__file__).resolve().parent
SCRIPT = HOME / "staged_xlsx.py"
FLAGGED = (HOME.parent / "example.xlsx").read_bytes()
PLAIN = (HOME.parent / "values.xlsx").read_bytes()
EXPECTED = {"sheet": 1, "row": 1, "columns": 1, "note": 1}


def run(cwd, env, *args, data=None, check=True):
    return sp.run(args, cwd=cwd, env=env, input=data, capture_output=True, check=check, timeout=40)


class StagedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cwd = self.root / "example folder"
        self.cwd.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_TERMINAL_PROMPT="0", HOME=str(self.root))
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("config", "user.name", "Local Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "core.hooksPath", str(self.root / "no-hooks"))

    def git(self, *args, data=None):
        return run(self.cwd, self.env, "git", *args, data=data).stdout

    def add(self, name, data):
        file = self.cwd / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        self.git("add", "--", name)
        return file

    def commit(self):
        self.git("commit", "-qm", "Synthetic baseline")

    def scan(self, status, counts, *, cwd=None):
        result = run(cwd or self.cwd, self.env, sys.executable, "-I", str(SCRIPT), "--json", check=False)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, {"none": 0, "clear": 0, "review": 1, "incomplete": 2}[status])
        parsed = json.loads(result.stdout)
        self.assertEqual(parsed["status"], status)
        self.assertEqual(tuple(parsed[k] for k in ("staged", "checked", "review", "skipped")), counts)
        self.assertEqual(parsed["findings"], {k: v * counts[2] for k, v in EXPECTED.items()})
        self.assertLessEqual(set(parsed), {"staged","checked","review","skipped","status","problem","findings"})
        if "problem" in parsed:
            self.assertIn(parsed["problem"], ("git","setup","limit"))
        return parsed

    def test_initial_and_no_change(self):
        self.scan("none", (0,0,0,0))
        (self.cwd / "untracked.xlsx").write_bytes(FLAGGED)
        self.add("data.csv", FLAGGED)
        self.scan("none", (0,0,0,0))
        self.add("demo.xlsx", FLAGGED)
        self.scan("review", (1,1,1,0))
        self.commit()
        self.scan("none", (0,0,0,0))

    def test_staged_bad_working_copy_clean(self):
        p = self.add("Payroll-Canary.xlsx", FLAGGED)
        p.write_bytes(PLAIN)
        before = self.git("write-tree")
        self.scan("review", (1,1,1,0))
        self.assertEqual(before, self.git("write-tree"))
        self.assertEqual(p.read_bytes(), PLAIN)
        self.assertEqual(self.git("show", ":Payroll-Canary.xlsx"), FLAGGED)
        for lang in ("de","en"):
            r = run(self.cwd, self.env, sys.executable, "-I", str(SCRIPT), "--lang", lang, check=False)
            self.assertEqual(r.returncode, 1)
            for hidden in (b"Payroll-Canary",b"veryHidden",b"Draft",b"example.xlsx",b"B2"):
                self.assertNotIn(hidden,r.stdout + r.stderr)

    def test_staged_clean_working_copy_bad(self):
        self.add("one.xlsx", FLAGGED)
        self.commit()
        self.add("one.xlsx", PLAIN).write_bytes(FLAGGED)
        self.scan("clear", (1,1,0,0))

    def test_two_modified_blobs(self):
        self.add("x.xlsx", PLAIN)
        self.add("y.xlsx", PLAIN)
        self.commit()
        self.add("x.xlsx", FLAGGED)
        self.add("y.xlsx", FLAGGED)
        self.scan("review", (2,2,2,0))

    def test_removed_after_staging(self):
        self.add("only-in-index.XLSX", FLAGGED).unlink()
        self.scan("review", (1,1,1,0))

    def test_staged_deletion(self):
        self.add("delete.xlsx", FLAGGED)
        self.commit()
        self.git("rm", "-q", "--", "delete.xlsx")
        self.scan("none", (0,0,0,0))

    def test_rename(self):
        self.add("book.bin", FLAGGED)
        self.commit()
        self.git("mv", "book.bin", "renamed.XlSx")
        self.scan("review", (1,1,1,0))
        self.commit()
        self.git("mv", "renamed.XlSx", "copy.xlsx")
        self.scan("review", (1,1,1,0))
        self.commit()
        self.git("mv", "copy.xlsx", "other.bin")
        self.scan("none",(0,0,0,0))

    def test_special_names_and_subdirectory(self):
        self.add("-Maßnahme [ü] #1.XLSX", FLAGGED)
        self.add("sub folder/clean.xlsx", PLAIN)
        self.git("config","diff.relative","true")
        self.scan("review", (2,2,1,0), cwd=self.cwd/"sub folder")

    @unittest.skipIf(os.name=="nt","POSIX filename test")
    def test_unusual_posix_paths(self):
        self.add("a\tline\nbreak.xlsx", FLAGGED)
        self.add(os.fsdecode(b"high-\xff.xlsx"), PLAIN)
        self.scan("review",(2,2,1,0))

    def test_invalid_or_lfs(self):
        self.add("broken.xlsx", b"unreadable")
        self.add("download.xlsx", b"version https://git-lfs.github.com/spec/v1\noid sha256:"+b"0"*64+b"\nsize 100\n")
        self.add("zero.xlsx", b"")
        self.scan("incomplete", (3,0,0,3))

    def test_mixed(self):
        for i, data in enumerate([PLAIN, FLAGGED, b"bad", FLAGGED]):
            self.add(f"{i}.xlsx", data)
        self.scan("incomplete", (4,3,2,1))

    def test_not_a_workbook_despite_mode(self):
        # Build a portable symlink entry directly in the disposable Git index.
        oid = self.git("hash-object", "-w", "--stdin",data=b"other.xlsx").decode().strip()
        self.git("update-index","--add","--cacheinfo",f"120000,{oid},link.xlsx")
        self.scan("incomplete", (1,0,0,1))

    def test_conflict(self):
        oid = self.git("hash-object","-w","--stdin",data=PLAIN).decode().strip()
        other = self.git("hash-object","-w","--stdin",data=FLAGGED).decode().strip()
        stages = f"100644 {oid} 2\tmerge.xlsx\n100644 {other} 3\tmerge.xlsx\n"
        self.git("update-index", "--index-info", data=stages.encode("ascii"))
        self.scan("incomplete",(1,0,0,1))

    def test_alternate_index(self):
        self.add("normal.xlsx", PLAIN)
        self.env["GIT_INDEX_FILE"] = str(self.root/"another-index")
        self.add("alternate.xlsx", FLAGGED)
        self.scan("review", (1,1,1,0))
        del self.env["GIT_INDEX_FILE"]
        self.scan("clear", (1,1,0,0))

    def test_size_cap(self):
        self.add("oversize.xlsx", b"z" * (10*1024*1024+1))
        self.scan("incomplete", (1,0,0,1))

    def test_total_size_cap(self):
        # Non-workbook blobs count toward the read budget even after a parse error.
        oid = self.git("hash-object","-w","--stdin",data=b"X"*(10*1024*1024)).decode().strip()
        self.git("update-index","--index-info",data="".join(
            f"100644 {oid}\t{i}.xlsx\n" for i in range(4)).encode("ascii"))
        self.add("last.xlsx", FLAGGED)
        self.scan("incomplete",(5,0,0,5))

    def test_file_count_cap(self):
        oid = self.git("hash-object","-w","--stdin",data=PLAIN).decode().strip()
        self.git("update-index","--index-info",data="".join(
            f"100644 {oid}\t{i}.xlsx\n" for i in range(65)).encode("ascii"))
        self.assertEqual(self.scan("incomplete",(65,0,0,65))["problem"],"limit")

    def test_outside_repository(self):
        self.env["GIT_CEILING_DIRECTORIES"]=str(self.root.parent)
        self.assertEqual(self.scan("incomplete",(0,0,0,0),cwd=self.root)["problem"],"git")

    def test_intent_to_add(self):
        (self.cwd/"later.xlsx").write_bytes(FLAGGED)
        self.git("add","--intent-to-add","--","later.xlsx")
        self.scan("none",(0,0,0,0))

    def test_output_when_dependency_missing(self):
        self.add("private.xlsx",FLAGGED)
        result=run(self.cwd,self.env,sys.executable,"-I","-S",str(SCRIPT),"--json",check=False)
        self.assertEqual(result.returncode,2)
        self.assertEqual(result.stderr,b"")
        self.assertEqual(json.loads(result.stdout)["problem"],"setup")


if __name__ == "__main__":
    unittest.main(verbosity=2)
