# SPDX-License-Identifier: Apache-2.0
"""Manual Calc action, operating only on the file explicitly chosen in the picker."""
import os
import stat
from urllib.parse import urlsplit

import uno
import unohelper
from com.sun.star.task import XJobExecutor
from com.sun.star.lang import XServiceInfo

SERVICE = "de.dasta.calc.xlsx.Inspector"
IMPLEMENTATION = "de.dasta.calc.xlsx.InspectorImpl"
MAX_INPUT = 10 * 1024 * 1024
TEXT = {
    "en": {
        "pick": "Check a saved XLSX file",
        "scope": "Sheet numbers include hidden sheets.\nOnly the saved file was checked. Unsaved edits are excluded.",
        "review": "Review before sharing",
        "none": "No findings for these four checks",
        "sheets": "Sheets checked",
        "count": "Findings",
        "sheet": "Hidden sheet", "row": "Hidden row", "columns": "Hidden columns", "note": "Cell note",
        "at": "Sheet",
        "hint": "Also review visible values, formulas and document properties. This result is not approval to share.",
        "limit": "Further findings not displayed",
        "failed": "Check incomplete. Select a saved, readable local XLSX file up to 10 MiB. Check the format and limits. Unsaved edits are excluded.",
    },
    "de": {
        "pick": "Gespeicherte XLSX-Datei prüfen",
        "scope": "Die Nummerierung zählt ausgeblendete Blätter mit.\nNur die gespeicherte Datei wurde geprüft. Ungespeicherte Änderungen fehlen.",
        "review": "Vor der Weitergabe prüfen",
        "none": "Kein Befund bei den vier Prüfungen",
        "sheets": "Geprüfte Blätter",
        "count": "Befunde",
        "sheet": "Ausgeblendetes Blatt", "row": "Ausgeblendete Zeile", "columns": "Ausgeblendete Spalten", "note": "Zellnotiz",
        "at": "Blatt",
        "hint": "Auch sichtbare Werte, Formeln und Dokumenteigenschaften prüfen. Dieser Bericht erteilt keine Freigabe.",
        "limit": "Weitere, nicht angezeigte Befunde",
        "failed": "Prüfung unvollständig. Bitte eine gespeicherte, lesbare lokale XLSX-Datei bis 10 MiB auswählen. Format und Grenzen prüfen. Ungespeicherte Änderungen sind nicht enthalten.",
    },
}


def language(ctx):
    """Use the LibreOffice UI locale rather than the workbook language."""
    try:
        try:
            locale = ctx.getValueByName("/singletons/com.sun.star.configuration.theDefaultProvider").getLocale()
        except Exception:
            provider = ctx.ServiceManager.createInstanceWithContext("com.sun.star.configuration.ConfigurationProvider",ctx)
            locale = provider.getLocale()
        return "de" if locale.Language.lower() == "de" else "en"
    except Exception:
        return "en"


def _snapshot(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def inspect_url(url):
    from dasta_calc_010.inspector import inspect_xlsx
    parts = urlsplit(url)
    if parts.scheme != "file" or parts.netloc or parts.query or parts.fragment:
        raise ValueError()
    path = uno.fileUrlToSystemPath(url)
    if not os.path.isabs(path) or path.startswith("//") or not path.lower().endswith(".xlsx"):
        raise ValueError()
    before = os.lstat(path)
    if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= MAX_INPUT:
        raise ValueError()
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if _snapshot(before) != _snapshot(os.fstat(stream.fileno())):
            raise OSError()
        data = stream.read(MAX_INPUT + 1)
        if len(data) != before.st_size or _snapshot(before) != _snapshot(os.fstat(stream.fileno())):
            raise OSError()
    if _snapshot(before) != _snapshot(os.lstat(path)):
        raise OSError()
    return inspect_xlsx(data)


def report(result, t):
    entries = result["findings"]
    lines = [t["review"] if entries else t["none"], "",
             f'{t["sheets"]} · {result["sheets"]}     {t["count"]} · {len(entries)}']
    for entry in entries[:8]:
        lines.append(f'{t["at"]} {entry["sheet"]}  ·  {t[entry["kind"]]}  ·  {entry["location"]}')
    if len(entries) > 8:
        lines.append(f'{t["limit"]} · {len(entries) - 8}')
    lines.extend(["", t["scope"], "", t["hint"]])
    return "\n".join(lines)


class Inspector(unohelper.Base, XJobExecutor, XServiceInfo):
    def __init__(self, ctx):
        self.ctx = ctx

    def getImplementationName(self):
        return IMPLEMENTATION

    def supportsService(self, name):
        return name in self.getSupportedServiceNames()

    def getSupportedServiceNames(self):
        return (SERVICE,)

    def trigger(self, event):
        if event != "inspect":
            return
        create = self.ctx.ServiceManager.createInstanceWithContext
        desktop = create("com.sun.star.frame.Desktop", self.ctx)
        model = desktop.getCurrentComponent()
        if not model or not model.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
            return
        parent = model.getCurrentController().getFrame().getContainerWindow()
        t = TEXT[language(self.ctx)]
        try:
            picker = create("com.sun.star.ui.dialogs.OfficeFilePicker", self.ctx)
            try:
                picker.initialize((uno.Any("short", 0),))
                picker.setTitle(t["pick"])
                picker.appendFilter("XLSX", "*.xlsx")
                picker.setMultiSelectionMode(False)
                if picker.execute() != 1:
                    return
                files = picker.getSelectedFiles()
                if len(files) != 1:
                    raise ValueError()
                url = files[0]
            finally:
                picker.dispose()
            result = inspect_url(url)
            message = report(result, t)
            style = "WARNINGBOX" if result["findings"] else "INFOBOX"
        except Exception:
            style, message = "ERRORBOX", t["failed"]
        toolkit = create("com.sun.star.awt.Toolkit", self.ctx)
        box = toolkit.createMessageBox(parent, uno.Enum("com.sun.star.awt.MessageBoxType",style),
                                       1, "DASTA XLSX Inspector", message)
        try:
            box.execute()
        finally:
            box.dispose()


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Inspector, IMPLEMENTATION, (SERVICE,))
