# Welche Excel-Datei landet wirklich im Commit?

[English](README.md) · [Beide Arbeitsmappen im Browser testen](https://www.dasta-gmbh.de/wissen/excel-inspector/)

Eine Preisliste wird für den nächsten Commit vorgemerkt. Danach fällt jemandem eine interne Notiz auf. Die Person bereinigt die Datei und speichert sie. Wird die neue Version jetzt automatisch veröffentlicht?

Git übernimmt die **vorgemerkte Fassung**. Wer nur den aktuellen Stand auf der Festplatte prüft, kann deshalb eine alte Notiz übersehen. Diese Übung verwendet ausschließlich zwei synthetische Arbeitsmappen. Die Grundübung ändert kein bestehendes Repository und installiert keinen Hook.

## In einem leeren Testordner nachvollziehen

Im Projektordner `examples/staged-xlsx` eine POSIX-Shell öffnen. Benötigt werden Git und Python 3.10 bis 3.14. Beim ersten Aufruf lädt pip die zwei festgelegten Abhängigkeiten herunter.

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
"$PY" -I "$LAB/staged_xlsx.py" --lang de
```

Obwohl jetzt die zweite, unauffällige Beispielmappe im Arbeitsordner liegt, meldet die Prüfung für die vorgemerkte Datei noch vier Merkmale. Ein ausgeblendetes Blatt, eine ausgeblendete Zeile, ein ausgeblendeter Spaltenbereich und eine klassische Zellnotiz sind enthalten. Der Rückgabewert 1 ist in diesem Schritt beabsichtigt.

```sh
test -n "${WORK:-}" &&
cd "$WORK/demo" &&
test -d .git && test -f release.xlsx &&
git add -- release.xlsx &&
"$PY" -I "$LAB/staged_xlsx.py" --lang de &&
"$PY" -I "$LAB/test_staged_xlsx.py"
```

Danach enthält der Git-Index die zweite Fassung. Der Rückgabewert ist 0. Die Tests erzeugen nur Wegwerf-Repositories. Für die Gegenprobe kann die erste Arbeitsmappe erneut in den Arbeitsordner kopiert werden. Solange sie dort bleibt und nicht vorgemerkt wird, ändert sich das Prüfergebnis nicht.

## Ergebnis verwenden

| Rückgabe | Status bei `--json` | Bedeutung |
|---|---|---|
| 0 | none | Keine vorgemerkte XLSX-Änderung im Prüfbereich. |
| 0 | clear | Kein Treffer bei den vier untersuchten Merkmalen. |
| 1 | review | Mindestens eine vorgemerkte Mappe manuell kontrollieren. |
| 2 | incomplete | Die Prüfung blieb unvollständig. Bereits festgestellte Treffer bleiben sichtbar. |

Ausgegeben werden nur Anzahlen. Namen, Zelladressen und Notiztexte bleiben aus der Meldung heraus. Das Programm verändert die Dateien und den Git-Index nicht. Die manuelle Freigabe bleibt erforderlich.

**Welche Fassung zählt?** Ein direkter Aufruf sieht nur den Index zum Zeitpunkt der Prüfung. Bei `git commit -a` und `git commit --only` kann Git für den eigentlichen Commit einen anderen Index zusammenstellen. Ein direkt ausgelöster Hook prüft den Index, den Git ihm für diesen Commit übergibt.

## Optionaler Git-Hook für die Übung

Das [Shell-Beispiel](pre-commit.direct) nutzt die virtuelle Umgebung der Übung. Die folgenden Befehle nur einmal im oben angelegten Testprojekt ausführen. Die Einstellung für den Hook gilt für genau einen Commitversuch. In anderen Projekten würde sie die gewohnten Hooks für diesen Aufruf ersetzen.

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

Der Versuch endet mit „Manual review required“. Vor dem Commit bleibt die ältere Mappe im Index. Der Hook muss dafür keine Änderungen der Arbeitskopie in einer Patchdatei sichern. Git selbst hat die vorgemerkte Datei bereits als Objekt gespeichert. Für diese Übung nur die mitgelieferten Beispieldaten verwenden.

## Alternative mit dem Framework pre-commit

**Lokale Kopien beachten.** Bei nicht vorgemerkten Änderungen kann das Framework im lokalen Cache Patchdateien mit Dateinamen und binären Excel-Inhalten hinterlassen. Das haben wir mit pre-commit 4.7.0 nachvollzogen. Vor der Nutzung Zugriff und Aufbewahrung des Caches klären. Der direkte Aufruf und der Shell-Hook oben benötigen dieses Framework nicht.

Im eigenen, vertrauenswürdigen Projekt kann ein Team `staged_xlsx.py` unter `tools/staged-xlsx/` ablegen und den Eintrag aus [pre-commit.example.yaml](pre-commit.example.yaml) in den vorhandenen Abschnitt `repos` übernehmen. Mit `pre-commit validate-config` und `pre-commit run staged-xlsx` testen. Das Framework kann bei der Einrichtung Pakete herunterladen. Die [Aktivierung](https://pre-commit.com/#install) erfolgt erst nach Abstimmung im Team. Auch mit `--all-files` kontrolliert diese Variante nur vorgemerkte Änderungen. Sie ist für den lokalen Arbeitsablauf gedacht und lässt sich überspringen.

## Grenzen

Die Prüfung liest reguläre, neu hinzugefügte oder geänderte Dateien, deren neuer Name auf `.xlsx` endet. Eine Umbenennung in diese Endung zählt. Eine Löschung oder Umbenennung aus dem Prüfbereich zählt nicht. Offene Konflikte, symbolische Links, LFS-Platzhalter und fehlende Git-Objekte führen zu einer unvollständigen Prüfung. Nur in vertrauenswürdigen lokalen Repositories ausführen.

Grenzen pro Lauf sind 64 Mappen, 10 MiB je Datei und insgesamt 40 MiB eingelesene XLSX-Daten. Die Bibliothek begrenzt zusätzlich die entpackte Größe und die Blattzahl. Untersucht werden explizite Markierungen in herkömmlichen unverschlüsselten OOXML-Tabellen sowie klassische Notizen. Formeln, Personenangaben in Zellen, Formatierungen, eingebettete Objekte, moderne Kommentare mit Antworten, Makros und Metadaten liegen außerhalb des Prüfumfangs. Ein leerer Bericht ist keine Freigabe.

[Quellen und Lizenzhinweise](README.md#credits) · OpenAI Codex unterstützte Entwicklung, Dokumentation und Tests.
