"""Conservative checks for four visibility features of a conventional XLSX."""
from io import BytesIO
from pathlib import Path
import posixpath
import re
from zipfile import ZipFile
from defusedxml.ElementTree import fromstring

S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
P = "{http://schemas.openxmlformats.org/package/2006/relationships}"
MAX = 10 * 1024 * 1024


class UnsupportedWorkbook(ValueError):
    """The selected checks could not be completed."""


def _check(ok):
    if not ok:
        raise UnsupportedWorkbook("Unsupported or incomplete XLSX")


def _column(n):
    _check(1 <= n <= 16384)
    s = ""
    while n:
        n, v = divmod(n-1, 26)
        s = chr(65+v) + s
    return s


def _hidden(element):
    value = element.get("hidden", "0")
    _check(value in ("true", "1", "false", "0"))
    return value in ("true", "1")


def _scan(z):
    parts = {i.filename for i in z.infolist()}
    _check(len(parts) == len(z.infolist()) <= 1024)
    _check(sum(i.file_size for i in z.infolist()) <= 32*1024*1024)
    _check(all(i.file_size <= 8*1024*1024 and not i.flag_bits & 1 and
               i.compress_type in (0, 8) for i in z.infolist()))
    _check(not any("vbaproject" in n.lower() or "threadedcomment" in n.lower() for n in parts))

    def xml(path):
        data = z.read(path)
        _check(b'<!DOCTYPE' not in data and b'<!ENTITY' not in data)
        return fromstring(data, forbid_dtd=True)

    def relations(path):
        folder, base = posixpath.split(path)
        filename = folder + "/_rels/" + base + ".rels"
        if filename not in parts:
            return {}
        root = xml(filename)
        _check(root.tag == P+"Relationships")
        rel = {}
        for link in root.findall(P+"Relationship"):
            key = link.attrib["Id"]
            _check(key not in rel)
            kind = link.attrib["Type"].rsplit("/", 1)[-1]
            _check(kind.lower() != 'threadedcomment')
            if kind not in ("worksheet", "comments"):
                continue
            _check(link.get("TargetMode", "Internal") == "Internal")
            target = posixpath.normpath(posixpath.join(folder, link.attrib["Target"])).lstrip("/")
            _check(target.startswith("xl/") and target in parts)
            rel[key] = (kind, target)
        return rel

    types = xml("[Content_Types].xml")
    _check(any(i.get('PartName') == '/xl/workbook.xml' and i.get('ContentType') ==
               'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml' for i in types))
    book = xml("xl/workbook.xml")
    _check(book.tag == S+"workbook")
    targets = relations("xl/workbook.xml")
    items, seen, comments = [], set(), set()
    sheets = book.findall(S+"sheets/"+S+"sheet")
    _check(0 < len(sheets) <= 100)
    for idx, sh in enumerate(sheets, 1):
        def add(kind, location):
            _check(len(items) < 5000)
            items.append(dict(sheet=idx, kind=kind, location=location))

        state = sh.get("state", "visible")
        _check(state in ("hidden", "veryHidden", "visible"))
        if state != "visible":
            add("sheet", state)
        kind, path = targets[sh.attrib[R+"id"]]
        _check(kind == "worksheet" and path not in seen)
        seen.add(path)
        root = xml(path)
        _check(root.tag == S+"worksheet" and root.find(S+"sheetData") is not None)
        for col in root.findall(S+"cols/"+S+"col"):
            if _hidden(col):
                a, b = int(col.attrib["min"]), int(col.attrib["max"])
                _check(a <= b)
                add('columns', _column(a)+":"+_column(b))
        for row in root.findall(S+"sheetData/"+S+"row"):
            if _hidden(row):
                n = int(row.attrib["r"])
                _check(1 <= n <= 1048576)
                add("row", str(n))
        for kind, note_path in relations(path).values():
            if kind != "comments":
                continue
            _check(note_path not in comments)
            comments.add(note_path)
            notes = xml(note_path)
            _check(notes.tag == S+"comments" and notes.find(S+"commentList") is not None)
            for cell in notes.findall(S+"commentList/"+S+"comment"):
                ref = cell.attrib["ref"]
                _check(re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,6}",ref))
                add("note", ref)
    for part in types:
        if part.get("ContentType","").endswith("spreadsheetml.comments+xml"):
            _check(part.attrib["PartName"].lstrip("/") in comments)
    return dict(sheets=len(sheets),findings=items)


def inspect_xlsx(source):
    """Read bytes or a local path. Returns positions only, raises on unsupported inputs."""
    try:
        if isinstance(source, bytes):
            data = source
        else:
            with Path(source).open("rb") as f:
                data = f.read(MAX+1)
        _check(0 < len(data) <= MAX)
        with ZipFile(BytesIO(data)) as archive:
            return _scan(archive)
    except Exception:
        raise UnsupportedWorkbook("Unsupported or incomplete XLSX") from None
