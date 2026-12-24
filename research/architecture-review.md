# Architektur-Review & Refactorings

Stand: 2026-12-22
Gegenstand: `initializing-agent-context` v1.1.1 (`733a1b4`)
Verwandt: [`skill-review-2026-12-22.md`](skill-review-2026-12-22.md),
[`benchmark-plan.md`](benchmark-plan.md)

## 0. Scope und Interpretation

Dieses Dokument bewertet die **Architektur des Skills** und visualisiert sie als
Mermaid-Diagramm. Es ist keine Bewertung des jAIwave-Systemdiagramms in
`server/docs/architecture.md`. Das IST-Diagramm ist aus dem Code und `SKILL.md`
abgeleitet, nicht aus einer bestehenden Diagrammdatei.

Die Architektur wird entlang von neun Dimensionen bewertet:

1. Verantwortlichkeiten und Kohäsion
2. Kopplung und Datenverträge
3. Trust Boundary und Sicherheit
4. Konfiguration und Scope-SSOT
5. Feedback-Loops und Testbarkeit
6. Erweiterbarkeit und Datengetriebenheit
7. Progressive Disclosure und Aktivierungskosten
8. Portabilität (Betriebssysteme, Shells)
9. Observability und Diagnose

## 1. IST-Architektur

```mermaid
flowchart TD
    A["Agent / User"] -->|"lädt Skill"| S["SKILL.md: Workflow Phasen 0-6"]
    S --> R["references/*.md + templates/*"]

    S --> SC["scan_repo.py"]
    S --> CH["check_agent_docs.py"]
    S --> SM["smoke_commands.py"]

    subgraph REPOZONE["Ziel-Repository (teilweise untrusted)"]
        REPO["Code, Docs, AGENTS.md, .env-Dateinamen"]
        DOCS["Markdown-Doku (untrusted Input)"]
        RUN["subprocess.run(shell=True)"]
    end

    REPO --> SC
    REPO --> CH
    DOCS --> SM

    SC --> FS["Fact Sheet: JSON/Text (Schema v1)"]
    CH --> CR["Check-Ergebnis: JSON/Text (kein Schema)"]
    SM --> EX["Extrahierte Kommandos + Klassifikation"]

    FS --> S
    CR --> S
    EX --> S

    EX -->|"opt-in: --run-safe / --run"| RUN
    RUN -->|"führt aus"| REPOZONE

    S -->|"schreibt"| ART["AGENTS.md, docs/*, .agent-docs.json, CI"]
    ART --> CH
    ART --> SM
    ART --> A

    style RUN fill:#ffe0e0,stroke:#c00,stroke-width:2px
    style DOCS fill:#fff4d6,stroke:#b8860b
    style REPO fill:#fff4d6,stroke:#b8860b
```

**Kurzlesart:** Drei unabhängige CLIs lesen dasselbe Repository mit jeweils
eigener Scope-Logik. Der Agent konsumiert Text/JSON und schreibt Artefakte zurück.
Der einzige Pfad, der Code ausführt, liegt in `smoke_commands.py` und teilt sich
die Trust Zone mit untrusted Repository-Dokumenten.

## 2. Bewertung des IST-Diagramms

| Dimension | Note | Befund |
|---|---:|---|
| Verantwortlichkeiten / Kohäsion | 6/10 | Scanner, Checker und Smoke sind getrennt. `smoke_commands.py` vereint aber Extraktion, Policy und Ausführung in einem Modul; `scan_repo.py` bündelt sehr viele Erkennungs-, Parse-, Unit-, State- und Render-Aufgaben in 1.151 Zeilen. |
| Kopplung / Datenverträge | 5/10 | Nur das Fact Sheet hat ein Schema (`agent-context-fact-sheet/v1`); Checker- und Smoke-JSON sind unspezifiziert. Die Skripte teilen keine gemeinsame Scope- oder Dateiliste; jede CLI walkt das Repo selbst. |
| Trust Boundary / Sicherheit | 3/10 | Docs sind untrusted Input und werden an `subprocess.run(..., shell=True)` weitergereicht. Die Klassifikation ist heuristisch; im Test wurden `cd ..`, `--help`-Skripte und `cat .env` ausgeführt. Die Doku nennt das teils „not a sandbox“, die Bezeichnung `safe` widerspricht dem. |
| Konfiguration / Scope-SSOT | 5/10 | Drei verschiedene Exclude-Listen (`scan_repo.py:45-61`, `check_agent_docs.py:65-75`/`os_walk`, `smoke_commands.py:43-48`), unterschiedliche Hidden-Dir-Regeln, Worktrees nicht automatisch erkannt. Konfiguration nur für den Checker (`.agent-docs.json`). |
| Feedback-Loops / Testbarkeit | 5/10 | Docs → Checker → Docs ist ein geschlossener mechanischer Loop. Es fehlt der Loop zu Evidenz/Kommandos und zur Außenwirkung (Benchmark). Tests decken 11 Fälle für 2.128 Skriptzeilen ab; keine Architektur-/Contract-Tests. |
| Erweiterbarkeit / Datengetriebenheit | 6/10 | Stack- und Kommando-Wissen steckt teils in Python-Konstanten, teils in Prose-Profilen (`references/profiles/*.md`). Neue Stacks/Kommandos erfordern Code- und Doku-Änderungen; Drift droht. Checker-Regeln sind hart codiert. |
| Progressive Disclosure | 6,5/10 | References und Profile werden nur bei Bedarf geladen; `SKILL.md` ist mit 426 Zeilen aber groß und wiederholt Inhalte aus References (Hard Cases, Gates). Kein Lite-Modus. |
| Portabilität | 6/10 | Python stdlib, UTF-8-sicher, CI über drei OS. Der Smoke-Runner ignoriert Fence-Sprachen und nutzt immer `shell=True`; PowerShell-Blöcke laufen unter Windows über `cmd.exe`. |
| Observability / Diagnose | 7/10 | JSON-Ausgaben, Summary und Warnings vorhanden; Scanner hat Schema-Version. Es fehlen einheitliche Exit-Code-/Fehlerverträge und ein aggregierter Audit-Report. |

**Gesamtbild IST-Architektur: ca. 5,5/10.** Das Konzept ist gut, die
Implementierung ist prototypisch gewachsen und hat besonders an der
Trust Boundary und am gemeinsamen Scope-Modell strukturellen Nachholbedarf.

## 3. Architektur-Findings

### ARC-01 (P0): Extraktion, Policy und Ausführung sind nicht getrennt

`smoke_commands.py` enthält:

- Extraktion (`extract`, `:163-203`),
- Klassifikation/Policy (`classify`, `:248-296`),
- Ausführung (`run_one`, `:299-323`),
- CLI und Reporting (`main`, `:339-422`).

Die Policy ist eine Kette aus Substring-/Regex-Checks, keine explizite
Allowlist. `--help`, `--list` usw. werden als `safe` gewertet, unabhängig davon,
ob sie vor oder hinter einem Skriptpfad stehen (`:282-283`). `info` umfasst
`cat ` und wird von `--run-safe` ausgeführt. `cwd` wird nicht gegen das Root
begrenzt (`:254-255`).

**Architekturfolge:** Untrusted Repository-Text kann beliebige Skripte
ausführen. Die Trust Boundary ist nicht im Code, sondern nur in der Doku
(„review the classification“). Das ist für ein Skill, das auf fremden Repos
läuft, unzureichend.

### ARC-02 (P0): Kein gemeinsames Repo-Scope-Modell

Drei unabhängige Walker/Exclude-Listen:

| Modul | Exclude-/Skip-Logik | Worktrees | Hidden Dirs |
|---|---|---|---|
| `scan_repo.py` | `SKIP_DIRS` (`:45-61`) + `ALLOWED_HIDDEN` (`:64-73`) | nur `nworktree`, `worktrees`, `.worktrees` | eigene Liste |
| `check_agent_docs.py` | `DEFAULT_CONFIG.exclude_dirs` (`:65-75`) + `exclude`-Globs + `os_walk` (`:288-297`) | Namesliste, kein `wt/` | eigene Liste |
| `smoke_commands.py` | `SKIP_DIRS` (`:43-48`) | nur `nworktree`, `worktrees`, `.worktrees` | eigene Liste |

Im jAIwave-Umbrella-Repo führte das dazu, dass `wt/wt-*` als Units erkannt und
64 `AGENTS.md` inklusive Worktree-Kopien geprüft wurden. Duplikatwarnungen
fluteten den Report. `scan_repo.py` liest `git worktree list --porcelain`
bereits (`:312-331`), nutzt die Pfade aber nicht für den Ausschluss.

**Architekturfolge:** Scope-Drift zwischen den Tools; ein Fix in einer Liste
wirkt nicht in den anderen; Worktree- und Monorepo-Erkennung ist inkonsistent.

### ARC-03 (P1): Kein shared Library-Layer, monolithische Skripte

`scan_repo.py` ist 1.151 Zeilen lang und enthält Konfiguration, Detection,
Parser, Unit-Building, State, Warnings, Render und CLI. `check_agent_docs.py`
hat 555 Zeilen mit fest verdrahteten Prüfungen. Es gibt keine gemeinsame
Bibliothek für Pfade, Markdown-Parsing, Regexe, JSON-Schemas oder Config.

**Architekturfolge:** Geringe Wiederverwendung, schwierige Testbarkeit,
Änderungen an gemeinsamen Konzepten (z. B. Secret-Pfade, Worktree-Excludes,
Unicode) müssen mehrfach gepflegt werden.

### ARC-04 (P1): Regeln sind Code statt Daten

Der Checker hat feste `DEFAULT_CONFIG`-Werte (`:51-76`) und feste Regeln in
Funktionen (`check_links`, `check_agent_file`, `check_index`,
`check_duplicates`). Es gibt:

- keine stabilen Rule-IDs (`DOC001`, …),
- keine rule-spezifischen Severities,
- keine per-Pfad-Konfiguration (z. B. `plans/AGENTS.md` braucht keine
  `Commands`),
- keine Evidenz-/Kommandoprüfung,
- keine Trennung von „Config-Fehler“, „Inhaltsfehler“ und „Warnung“.

`--strict` macht alle Warnungen zu Exit-Code 1; dadurch wird Boilerplate
belohnt und Minimalität bestraft.

### ARC-05 (P1): Feedback-Loop endet an der Oberfläche

Die IST-Architektur prüft Format (Links, Größe, Ownership) und extrahiert
Kommandos, aber sie schließt den Kreis nicht:

- `path:line`-Evidenz wird nicht gegen den Code geprüft.
- `npm run <script>` wird nicht gegen `package.json` geprüft.
- Lokale Skriptpfade werden nicht auf Existenz geprüft.
- Scanner-Fakten und Checker-Ergebnisse sind nicht miteinander verknüpft.
- Es gibt keinen Benchmark-/Outcome-Loop im Repository.

Damit ist die automatische Verifikation auf mechanische Oberfläche begrenzt;
die inhaltliche Verifikation bleibt beim Agenten/Menschen.

### ARC-06 (P1): Keine Präzedenz- und Vertrauensregel in Artefakten

Die Templates (`templates/AGENTS.root.md`, `AGENTS.unit.md`) enthalten
Invarianten mit `Evidence: path:line`, aber keinen Satz wie „Code und Tests
haben Vorrang vor dieser Datei“. Die Studie `Stale Instruction Files Override
the Code` zeigt: Ohne diesen Satz folgen Agenten in 90,1 % der Fälle der
veralteten Datei statt dem Code. Der Checker kann semantische Staleness nicht
erkennen.

### ARC-07 (P1): Progressive Disclosure nur halb umgesetzt

References und Profile sind gut ausgelagert. `SKILL.md` wiederholt aber:

- Hard Cases (Empty/Undocumented/Monorepo/Docs-only) aus `references/state-*.md`,
- Output Contract/Quality Gates aus Phase 5,
- Teile der Non-Negotiables in den Phasen.

426 Zeilen Hauptdatei sind kein monolithisches Bündel wie ein 2.000-Zeilen-Skill,
aber deutlich über einem fokussierten Kern. Es gibt keinen expliziten Lite-Pfad
für kleine Repos; der Workflow kann teurer sein als der Nutzen.

### ARC-08 (P2): Portabilität der Ausführung

Fence-Sprachen werden erkannt (`SHELL_LANGS`, `:41`), aber nicht gespeichert.
`run_one` nutzt `shell=True` ohne Shell-Adapter. PowerShell-Syntax (`$env:`,
Backtick-Zeilenfortsetzung) in einem `powershell`-Fence wird unter Windows über
`cmd.exe` ausgeführt. Das erzeugt falsche Fehlschläge und ist ein
Sicherheitsunterschied.

### ARC-09 (P2): Keine strukturierten Verträge für Checker/Smoke

Der Scanner nutzt `schema: agent-context-fact-sheet/v1`. Checker- und
Smoke-JSON haben keine Schemas, keine Version und keine gemeinsame Exit-Code-
Dokumentation. Ein späterer Benchmark-Harness muss die Textausgaben parsen oder
sich auf unversionierte JSON-Strukturen verlassen.

## 4. SOLL-Architektur

```mermaid
flowchart LR
    subgraph POLICY["Policy Layer: SKILL.md (schlank) + procedures"]
        SK["SKILL.md: Trigger, Grenzen, Router"]
        PROC["references/procedures/*.md: bootstrap, audit, repair"]
    end

    subgraph SCOPE["Repo-Scope Layer (read-only, shared)"]
        CFG[".agent-context.json / .agent-docs.json"]
        RS["repo_scope.py: walk, excludes, worktrees, profiles"]
    end

    subgraph ANALYSIS["Pure Analysis Layer (no execution)"]
        SCAN["scanner: fact sheet"]
        RULES["checker rule engine: links, anchors, size, sections, ownership"]
        EVID["evidence + command verifier"]
        EXT["command extractor"]
    end

    subgraph REPORT["Report Layer"]
        REP["audit-report.json (versioned schema)"]
    end

    subgraph EXEC["Execution Gateway (opt-in, isoliert)"]
        DRY["dry-run report"]
        GATE["allowlist + argv parsing + cwd confinement + shell adapter + timeout"]
        SANDBOX["optional sandbox/container"]
    end

    subgraph ARTIFACTS["Artifacts & Feedback"]
        DOCS["AGENTS.md / docs / templates (Code wins)"]
        CI["CI / pre-commit / check scripts"]
        EVAL["eval/ benchmark harness + result fixtures"]
    end

    POLICY --> SCOPE
    SCOPE --> ANALYSIS
    ANALYSIS --> REPORT
    REPORT --> POLICY
    POLICY --> DOCS
    DOCS --> ANALYSIS
    DOCS --> CI
    CI --> REPORT
    POLICY --> DRY
    DRY --> GATE
    GATE --> SANDBOX
    POLICY --> EVAL
    EVAL --> CI
```

**Kernänderungen gegenüber IST:**

1. **Explizite Trust Boundary:** Analyse ist strikt read-only; Ausführung ist
   ein separater, opt-in Gateway mit Allowlist, Argv-Parsing, CWD-Confinement,
   Shell-Adapter, Timeout und optionalem Sandbox. `--run-safe` verschwindet.
2. **Ein Scope-Modell:** Eine gemeinsame `repo_scope`-Bibliothek liefert
   Dateiliste, Worktree-Ausschluss und Config an Scanner, Checker und Extractor.
3. **Regel-Engine statt Monolith:** Stabile Rule-IDs, Severities,
   per-Pfad-Overrides; Evidenz- und Kommandoprüfung als eigene Regeln.
4. **Versionierte Verträge:** JSON-Schemas und ein optionaler aggregierter
   `audit-report.json` für Benchmarking und CI.
5. **Outcome-Loop:** Benchmark-Harness liegt außerhalb des Runtime-Skills und
   speist Ergebnisse in die Weiterentwicklung.
6. **Schlanker Policy-Layer:** `SKILL.md` als Router; Prozeduren in References;
   ein Lite-Pfad.

## 5. Refactoring-Roadmap

| ID | Refactoring | Prio | Aufwand | Akzeptanz |
|---|---|---:|---:|---|
| R-01 | `smoke_commands` in `extract.py`, `classify.py`, `runner.py` trennen; `runner` ohne `shell=True`, mit Argv, CWD-Guard, Allowlist, Shell-Adapter, Timeout; `--run-safe` entfernen/umbenennen | P0 | M | `cd ..`, `python x.py --help`, `npm run custom -- --help`, `cat .env` werden nie als `safe`/`info` ausgeführt; Sicherheitsfixtures grün |
| R-02 | Gemeinsames `repo_scope.py` + Config-Erweiterung; automatischer Worktree-Ausschluss via `git worktree list --porcelain`; gleiche Excludes in allen Tools | P0 | S–M | jAIwave-Umbrella: keine `wt/`-Units/Duplikate; ein Config-Ort |
| R-03 | Checker-Engine: Rule-IDs/Severity, per-Pfad-Config, Anker-Duplikate + same-file Anker, `CLAUDE.md`-Inhaltsprüfung | P1 | M | `docs/a.md#setup-1` und `#missing` werden korrekt geprüft; per-Pfad-Overrides testbar |
| R-04 | Evidenz- und Kommandoverifier: `path:line`, `npm run` gegen `package.json`, lokale Skriptpfade; als Checker-Regeln | P1 | M | Fixture mit veraltetem `path:line`/Kommandos schlägt fehl |
| R-05 | Templates: Präzedenzregel „Code/Tests gewinnen“, `verified`-Zeitbezug, `Open questions` für `inferred`/`unknown` | P1 | S | Template-Review + Checker-Regel vorhanden |
| R-06 | Skripte in ein `agent_context`-Paket aufteilen; Top-Level-CLIs bleiben dünne Wrapper; shared Markdown-/Path-/JSON-Helfer | P1 | M | Alle bisherigen CLI-Aufrufe bleiben kompatibel; Tests importieren Module statt Skripte zu laden |
| R-07 | `SKILL.md` auf Kernrouter kürzen; Hard Cases/Phasen-Details in `references/procedures/`; Lite-Pfad | P1 | S–M | `SKILL.md` deutlich kürzer; keine Duplikate; Aktivierungskosten gesenkt |
| R-08 | Stack-/Kommando-Wissen datengetrieben (JSON-Registry) oder aus Profilen generieren; Drift-Test | P2 | M | Neuer Stack nur an einer Stelle; Test prüft Profil/Registry-Konsistenz |
| R-09 | Versionierte JSON-Schemas + optionaler `audit`-Aggregator (`scan + check + smoke --dry-run`) | P2 | M | JSON-Outputs validieren gegen Schemas; ein Report für CI/Benchmark |
| R-10 | Testausbau: Security-, Contract-, Golden-JSON-, Monorepo-, Docs-only-, PowerShell-/Windows-Tests; Coverage-Ziel | P1 | M | Neue Tests decken alle ARC-Findings ab |
| R-11 | Benchmark-Harness gemäß [`benchmark-plan.md`](benchmark-plan.md) | P2 | L | Ergebnisbericht mit gepaarten Effekten, CIs, Kosten, Safety-Metriken |

### Vorgeschlagene Modulstruktur

```text
scripts/
  agent_context/
    __init__.py
    repo_scope.py        # one walker/config/worktree policy
    json_io.py           # schema-versioned output helpers
    scanner/
      detect.py          # languages, manifests, docs, tests, ci, deploy, db
      commands.py        # package.json/pyproject/Makefile/compose parsing
      units.py           # unit building and state
      render.py
    checker/
      engine.py          # rule registry, config, per-path overrides
      rules_links.py     # links + GitHub anchors (incl. duplicates)
      rules_sections.py  # sections, size, ownership, volatile, mojibake
      rules_index.py     # parent/child coverage, duplicates
      rules_verify.py    # evidence path:line + command manifest checks
    smoke/
      extract.py         # markdown fenced command extraction
      classify.py        # pure policy, no execution
      runner.py          # opt-in gateway, allowlist, cwd confinement, shell adapter
  scan_repo.py           # thin CLI wrapper
  check_agent_docs.py    # thin CLI wrapper
  smoke_commands.py      # thin CLI wrapper
  audit.py               # optional aggregator
```

Die Aufteilung erhält das öffentliche CLI-Verhalten und die Zero-Dependency-
Eigenschaft, verbessert aber Testbarkeit, Verantwortlichkeiten und die
Trust Boundary.

## 6. Architektur-Urteil

Die **Konzeptarchitektur** ist gut: klare Phasen, getrennte Analysewerkzeuge,
progressive Referenzen, Wartungsvertrag. Die **implementierte Architektur** ist
ca. 5,5/10, weil:

- die einzige ausführende Komponente gleichzeitig untrusted Input parst,
  heuristisch klassifiziert und mit `shell=True` ausführt;
- drei Tools drei verschiedene Repo-Scopes definieren;
- Regeln und Verträge nicht als Daten/Schemas formalisiert sind;
- der Feedback-Loop nur Format prüft und keine Evidenz/Kommandos/Outcomes;
- die Hauptdatei zu groß ist und keinen Lite-Pfad hat.

Mit R-01 und R-02 (P0) wird die Architektur sicher und konsistent; mit R-03 bis
R-07 wird sie wartbar und minimal; mit R-10 und R-11 wird sie empirisch prüfbar.
