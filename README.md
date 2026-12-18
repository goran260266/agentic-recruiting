# langchain-project

## Projektstruktur

```text
Agentic_Recruiting/
|-- .gitignore                   Git-Ausschlussregeln
|-- .python-version              Python-Version
|-- pyproject.toml               Projektkonfiguration und Abhängigkeiten
|-- README.md                    Projektdokumentation
|-- uv.lock                      Festgelegte Abhängigkeitsversionen
|-- src/
|   `-- agentic_recruiting/
|       |-- __init__.py          Python-Paket
|       |-- graph.py             Agentenablauf und HR-Benachrichtigung
|       |-- main.py              E-Mail-Abruf und Programmstart
|       |-- prompts.py           Bewertungskriterien und Datenmodelle
|       |-- py.typed             Kennzeichnung für Typprüfung
|       `-- documents/           Dokumentenverzeichnis
|-- tests/
|   |-- test_agent.py            Tests für Agent und E-Mail-Ablauf
|   `-- test_start.py            Testdatei
```

## 1. Projekt erstellen (PowerShell)

### 1.1 Verzeichnis anlegen und hineinwechseln

```powershell
mkdir "C:\Artificial Intelligence\Agentic_Recruiting"
cd C:\Artificial Intelligence\Agentic_Recruiting
```

### 1.2 Projektverzeichnis bereinigen und initialisieren

Löschen Sie alte Restdateien, um Konflikte zu vermeiden, und initialisieren Sie die Library-Struktur:

```bash
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue .venv, src, tests, pyproject.toml, uv.lock, README.md, .python-version
uv init --lib
```

### 1.3 Testverzeichnis anlegen

Erstellen Sie manuell den Ordner für Unit-Tests und eine erste leere Testdatei:

```bash
New-Item -ItemType Directory -Path "tests"
New-Item -ItemType File -Path "tests\test_dl.py"
```

### 1.4 Abhängigkeiten hinzufügen

```bash
uv add langchain langchain-openai langchain-community langchain-openrouter python-dotenv
```

### 1.5 Dev-Abhängigkeiten hinzufügen

```bash
uv add --dev pytest ipykernel
```

## 2. Verwendung

### 2.1 uv installieren (einmalig, z. B. auf einem anderen Rechner)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2.2 Projekt klonen und ausführen

```powershell
git clone <URL-des-GitHub-Repos>
cd Agentic_Recruiting

# Umgebung aus pyproject.toml/uv.lock herstellen
uv sync

# Tests ausführen
uv run pytest
```

### 2.3 VS-Code-Extensions übernehmen

Die empfohlenen Extensions stehen in `.vscode/extensions.json` und werden mit dem Repository versioniert. Nach dem `git clone` und dem Öffnen des Ordners in VS Code erscheint ein Hinweis, diese Extensions zu installieren.

Alternativ per Terminal installieren:

```powershell
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension ms-python.debugpy
code --install-extension ms-python.vscode-python-envs
code --install-extension charliermarsh.ruff
code --install-extension ms-toolsai.jupyter
code --install-extension tamasfe.even-better-toml
code --install-extension ms-vscode.powershell
code --install-extension davidanson.vscode-markdownlint
```

Alle Extensions des eigenen Rechners (unabhängig vom Projekt) lassen sich mit `Settings Sync` (`Ctrl+Shift+P`, dann `Settings Sync: Turn On`) oder per Export übertragen:

```powershell
# Auf dem alten Rechner exportieren
code --list-extensions > extensions.txt

# Auf dem neuen Rechner installieren
Get-Content extensions.txt | ForEach-Object { code --install-extension $_ }
```

## 3. Funktionstest

Sie können überprüfen, ob das Projekt korrekt importiert werden kann und die virtuelle Umgebung aktiv ist, indem Sie die Standardfunktion `hello()` aus dem Terminal heraus aufrufen:

```bash
uv run python -c "import agentic_recruiting; print(agentic_recruiting.hello())"
```

**Erwartete Ausgabe:**

```text
Hello from agentic-recruiting!
```

## 4. Codeprüfungen

Ruff prüft den Python-Code auf Stil- und Fehlerregeln, einschließlich ungenutzter Imports.
Mypy prüft statisch, ob die Typen im Code zu den Annotationen und Verwendungen passen.

```powershell
# Lint- und Fehlerregeln prüfen
uv run ruff check .

# Automatisch korrigierbare Befunde beheben
uv run ruff check --fix .

# Typen im Python-Paket prüfen
uv run mypy src/Agentic_Recruiting
```

### 4.1 Testabdeckung (Coverage) messen

Um zu sehen, wie viel Prozent Ihres Codes durch Tests abgedeckt sind, fügen Sie das Tool hinzu und starten den Report:

```bash
uv add --dev pytest-cov
uv run pytest --cov=agentic_recruiting --cov-report=term-missing
```

## 5. Aufräumen & Git-Vorbereitung

Sollten durch das Coverage-Tool oder Ihre IDE temporäre Dateien (wie `coverage.json`) erzeugt werden, können Sie diese löschen und eine `.gitignore`-Datei anlegen, damit temporäre Python-Dateien und Umgebungsvariablen nicht im Projekt stören:

```bash
# Temporäre JSON-Berichte löschen
Remove-Item "coverage.json" -ErrorAction SilentlyContinue
```

API-Schlüssel in einer `.env`-Datei im Projektverzeichnis ablegen:

## 6. Git-Repository initialisieren

### 6.1 `.gitignore` anlegen

Legen Sie die Datei `.gitignore` im Projektverzeichnis an, damit virtuelle Umgebung, Caches, Coverage-Berichte und die `.env`-Datei mit den API-Schlüsseln nicht versioniert werden:

```powershell
@"
# Virtuelle Umgebung
.venv/

# Python-Artefakte
__pycache__/
*.py[cod]
*.egg-info/
dist/
build/

# Test-, Lint- und Typ-Caches
.pytest_cache/
.ruff_cache/
.mypy_cache/

# Coverage-Berichte
.coverage
coverage.json
htmlcov/

# Umgebungsvariablen und Geheimnisse
.env
"@ | Set-Content -Encoding utf8 .gitignore
```

`uv.lock` und `.python-version` sollten dagegen versioniert werden, damit die Umgebung reproduzierbar bleibt.

### 6.2 Repository initialisieren und ersten Commit erstellen

```powershell
git init
git add .
git status
git commit -m "Initial commit"
```

Prüfen Sie mit `git status` vor dem Commit, dass `.venv/` und `.env` nicht in der Liste der hinzugefügten Dateien erscheinen.

## 7. E-Mail-Empfang und HR-Versand testen

### Vorbereitung

- In der `.env` das Bewerbungspostfach als `EMAIL_USER` und die HR-Adresse als `HR_RECIPIENT` eintragen. Das Passwort für das Bewerbungspostfach gehört in `EMAIL_PASS`.
- Für ein WEB.DE-Bewerbungspostfach `IMAP_SERVER=imap.web.de` und `SMTP_SERVER=smtp.web.de` setzen und den [IMAP-Zugriff bei WEB.DE aktivieren](https://hilfe.web.de/pop-imap/einschalten.html).
- Einen gültigen OpenRouter-API-Schlüssel als `OPENROUTER_API_KEY` eintragen. Ein OpenAI-API-Schlüssel ist nicht erforderlich. Die Modellaufrufe können Kosten verursachen.
- Optional `OPENROUTER_FAST_MODEL` für den E-Mail-Filter und `OPENROUTER_MODEL` für die Bewertung setzen. Standard für beide ist `openai/gpt-4o-mini`, abgerechnet über OpenRouter. Die gewählten Modelle müssen dort verfügbar sein und strukturierte Ausgaben unterstützen. `CHAT_PROVIDER` und `CHAT_MODEL` werden von diesem Agenten nicht ausgewertet.
- Zugangsdaten nicht weitergeben oder in Git einchecken. Bereits offengelegte Passwörter und Schlüssel ändern beziehungsweise widerrufen und erneuern.
- Möglichst ein separates Testpostfach verwenden: Das Programm verarbeitet **alle ungelesenen E-Mails** im konfigurierten Posteingang und kann echte Nachrichten an HR senden.

### IMAP bei WEB.DE prüfen

1. Am Computer bei [WEB.DE](https://web.de) mit dem als `EMAIL_USER` eingetragenen Postfach anmelden.
2. Oben auf die Namensinitialen und anschließend auf **E-Mail-Einstellungen** klicken.
3. Unter **E-Mail empfangen** den Punkt **POP3/IMAP** auswählen.
4. Prüfen, ob **POP3- und IMAP-Zugriff erlauben** eingeschaltet ist. Falls nicht, einschalten und die angezeigte Sicherheitsfrage lösen.

Eine bebilderte Anleitung gibt es in der [WEB.DE-Hilfe](https://hilfe.web.de/pop-imap/einschalten.html).

### Ablauf

1. Eine Testbewerbung von `zivozdrav.andrejevic@web.de` an das als `EMAIL_USER` konfigurierte Postfach senden, beispielsweise `goran.andrejevic@web.de`. Als Betreff etwa `Bewerbung als AI Engineer` und als Anhang einen Lebenslauf im PDF-Format verwenden. Für den Test möglichst erfundene Daten und ein PDF mit auswählbarem Text verwenden.
2. Die Nachricht im Bewerbungspostfach ungelesen lassen.
3. Im Terminal im Projektverzeichnis den Agenten starten:

	```powershell
	uv run python -m agentic_recruiting.main
	```

4. Das Programm ruft ungelesene Nachrichten ab, bewertet erkannte Bewerbungen und sendet die Bewertung an die als `HR_RECIPIENT` konfigurierte Adresse, beispielsweise `vidosava.andrejevic@web.de`. Der Fortschritt und eventuelle Fehler erscheinen im Terminal.
5. Das HR-Postfach einschließlich Spam-Ordner auf die Bewertung prüfen. Das Programm anschließend mit `Strg+C` beenden.

Der Agent prüft das Postfach standardmäßig alle 300 Sekunden. Bei einem Verarbeitungsfehler bleibt die Nachricht ungelesen und wird beim nächsten Durchlauf erneut versucht.

