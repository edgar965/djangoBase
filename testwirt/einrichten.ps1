# Prüf-Wirt von djangoBase einrichten (16.12.2026). Aufruf: pwsh -File testwirt\einrichten.ps1 [-Ziel <Ordner>]
# Der Wirt liegt NEBEN dem Repo (Vorgabe ..\djangoBase_testwirt): Über einem Wirt im Repo-Ordner hielte
# Werkzeug.wurzel() das ganze djangoBase-Repo für das Projekt (settings.py). Jeder Aufruf kopiert settings.py und
# urls_host.py neu hinüber — die Fassung im Repo gilt; dort ändern, nicht im Wirt.
# Python 3.10 ist die kleinste Fassung, die pyproject.toml erlaubt: Was dort läuft, läuft bei allen Konsumenten.
# djangoBase kommt editierbar hinein, mit dem Extra „codequalitaet“ — ohne radon, pyflakes, pycodestyle und ruff
# überspringt die Suite deren Prüfungen.
# Danach im Wirt: venv310\Scripts\python.exe -m django test djangobase --settings=settings --noinput

param([string]$Ziel = '')

$ErrorActionPreference = 'Stop'
$vorlage = $PSScriptRoot
$repo = Split-Path $vorlage -Parent
if (-not $Ziel) { $Ziel = Join-Path (Split-Path $repo -Parent) 'djangoBase_testwirt' }
New-Item -ItemType Directory -Force $Ziel | Out-Null
Copy-Item (Join-Path $vorlage 'settings.py'), (Join-Path $vorlage 'urls_host.py') $Ziel -Force

$umgebung = Join-Path $Ziel 'venv310'
$python = Join-Path $umgebung 'Scripts\python.exe'
if (-not (Test-Path $python)) {
    py -3.10 -m venv $umgebung
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.10 fehlt (py -3.10).' }
}
& $python -m pip install -e ($repo + '[codequalitaet]')
if ($LASTEXITCODE -ne 0) { throw 'pip install ist fehlgeschlagen.' }
& $python -m django --version
"Wirt: $Ziel"
