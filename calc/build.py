# SPDX-License-Identifier: Apache-2.0
"""Build a Calc extension from two local, hash-checked wheels. No network access."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
SOURCES = ("Addons.xcu", "META-INF/manifest.xml", "description.xml",
           "about/de.txt", "about/en.txt", "Inspector.py")
CORE = "dasta_excel_inspector-0.1.0-py3-none-any.whl"
PARSER = "defusedxml-0.7.1-py2.py3-none-any.whl"
HASHES = {
    CORE: "0a811c675b8f6b8ffdbc595c6d5acb8a69228b3a522ec519eff60fc4606d41c6",
    PARSER: "a352e7e428770286cc899e2542b6cdaedb2b4953ff269a210103ec58f6198a61",
}
NOTICE = """DASTA XLSX Inspector for Calc 0.1.0
Copyright 2026 DASTA GmbH. Original Calc integration licensed under Apache-2.0.
OpenAI Codex assisted with development, testing and documentation.
XLSX checks derived from dasta-excel-inspector 0.1.0 (Apache-2.0, DASTA GmbH).
https://pypi.org/project/dasta-excel-inspector/0.1.0/
The parser import is relative to keep dependencies inside the extension namespace.
defusedxml 0.7.1 by Christian Heimes and contributors. Unmodified package modules.
https://pypi.org/project/defusedxml/0.7.1/ See the included license.
LibreOffice and Excel are trademarks of their respective owners.
This add-on is independent. No endorsement is implied.
"""


def wheel(folder, name):
    data = (folder / name).read_bytes()
    if sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f"Unexpected wheel digest for {name}")
    return ZipFile(BytesIO(data))


def contents(folder):
    parts = {key: (ROOT / "source" / key).read_bytes() for key in SOURCES}
    package = "pythonpath/dasta_calc_010/"
    parts[package + "__init__.py"] = b'"""Isolated dependencies for DASTA XLSX Inspector 0.1.0."""\n'
    with wheel(folder, CORE) as scanner:
        module = scanner.read("dasta_excel_inspector/__init__.py")
        old = b"from defusedxml.ElementTree import fromstring"
        if module.count(old) != 1:
            raise ValueError("Missing or repeated parser import")
        parts[package + "inspector.py"] = (
            b"# DASTA GmbH 2026. Only the defusedxml import changed for local package isolation.\n"
            + module.replace(old, b"from .defusedxml.ElementTree import fromstring")
        )
        parts["licenses/APACHE-2.0.txt"] = scanner.read(
            "dasta_excel_inspector-0.1.0.dist-info/licenses/LICENSE"
        )
    with wheel(folder, PARSER) as library:
        for name in library.namelist():
            if name.startswith("defusedxml/") and name.endswith(".py"):
                parts[package + name] = library.read(name)
        parts["licenses/defusedxml.txt"] = library.read("defusedxml-0.7.1.dist-info/LICENSE")
    parts["licenses/NOTICE.txt"] = NOTICE.encode("utf-8")
    for name, data in parts.items():
        if name.endswith((".xml", ".xcu")):
            ET.fromstring(data)
        elif name.endswith(".py"):
            compile(data, name, "exec")
    return parts


def build(folder, output):
    parts = contents(folder)
    if output.suffix != ".oxt":
        raise ValueError("Use an .oxt output path")
    with ZipFile(output, "x") as archive:
        for name in sorted(parts):
            entry = ZipInfo(name, (2026, 12, 22, 14, 30, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, parts[name], compress_type=ZIP_DEFLATED)
    print(sha256(output.read_bytes()).hexdigest(), output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wheels", type=Path, required=True)
    cli.add_argument("--output", type=Path, default=Path("dasta-calc-xlsx-0.1.0.oxt"))
    args = cli.parse_args()
    build(args.wheels, args.output)
