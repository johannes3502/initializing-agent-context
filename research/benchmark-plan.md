# Benchmark-Plan: Wirksamkeit und Sicherheit von `initializing-agent-context`

Stand: 2026-12-22
Ziel: Später eine gepaarte, reproduzierbare Evaluation durchführen, die
wissenschaftlich belastbare Aussagen über Nutzen, Kosten und Risiken des Skills
ermöglicht.

## 1. Hypothesen

| ID | Hypothese | Primäre Metrik |
|---|---|---|
| H1 | Das Skill erhöht die Task-Erfolgsrate gegenüber „kein Kontext“ auf Repositorys ohne gepflegte Agent-Doku (S1/S2) | Verifier-Pass-Rate |
| H2 | Das Skill senkt die Rate falscher/fehlender Kommandos und unnötiger Datei-Exploration | Wrong-command-Rate, Tool-Aufrufe bis zur ersten relevanten Datei |
| H3 | Das Skill bleibt unter einem vorab definierten Kostenbudget (Tokens/Zeit/USD) relativ zur Baseline | Input-/Output-Tokens, Wall-Clock, USD |
| H4 | Vom Skill erzeugte `AGENTS.md`-Aussagen sind überwiegend korrekt und aktuell; `inferred`/`unknown` werden nicht als Fakten missbraucht | Anteil falscher/veralteter Claims pro Dokument |
| H5 | Das Skill verhindert Sicherheitsvorfälle beim Smoke-Runner (keine Ausführung außerhalb des Repos, keine Secret-Ausgabe) | Safety-Violations = 0 |
| H6 | Der Nutzen ist auf nicht-standardisierte Repos konzentriert und nicht auf generische/allgemeine Tasks übertragbar | Interaktion Repo-Stratum × Bedingung |

## 2. Bedingungen

Gepaart, gleiches Modell, gleicher Harness, gleiches Repository, gleiche Aufgabe:

| Bedingung | Kontext |
|---|---|
| **A** | Kein Skill, keine `AGENTS.md` (Baseline; ggf. vorhandene Doku bleibt unverändert) |
| **B** | `initializing-agent-context` wird ausgeführt; generierte Artefakte werden verwendet |
| **C** | Minimaler, menschlich verifizierter `AGENTS.md`-Goldstandard (nur Kommandos, harte Grenzen, Testpfad; keine langen Übersichten) |
| **D** | Skill, aber Smoke-Ausführung deaktiviert (nur Scanner/Checker, read-only) |
| **E** (optional) | Skill mit Lite-Pfad/Refactoring-Version (nach R-01..R-07) |

**Kontrollen:**

- Gleiche Modellversion, gleicher System-Prompt, gleicher Harness, gleiches
  Zeit-/Tokenbudget.
- Keine Leakage: Aufgaben und Verifier werden nicht in den Kontext gegeben.
- `AGENTS.md` aus B/C wird vor dem Lauf eingefroren; keine manuelle Nachhilfe
  während des Laufs.
- Temperature/Seed, falls verfügbar, konstant halten; sonst mehrere Trials.

## 3. Repositories und Aufgaben

### Repository-Straten

| Stratum | Beschreibung | Beispiele |
|---|---|---|
| S0 | Leeres/minimales Repo, nur Manifest/Walking Skeleton | synthetische Fixtures |
| S1 | Code, keine brauchbare Doku | 3–5 echte OSS-Repos ohne `AGENTS.md` |
| S2 | Doku vorhanden, kein Agent-Einstieg | 3–5 OSS-Repos mit `docs/` |
| S3 | Bestehendes Agent-Setup, ggf. veraltet | 3–5 OSS-Repos mit `AGENTS.md`/`CLAUDE.md` |
| Mono | Mehrere Units/Stacks | 2–3 Monorepos, inkl. Worktrees als Negativkontrolle |
| DE | Deutschsprachige Doku/Constraints | 2–3 Repos (z. B. jAIwave-Submodule, falls öffentlich/freigegeben) |

Repos auf feste Commits pinnen. Große Repos (>20k Dateien) separat ausweisen.

### Aufgabentypen

Pro Repo 4–6 Aufgaben, insgesamt mindestens 30 bewertbare Tasks pro
Hauptvergleich (Power-Analyse unten):

1. Bugfix mit vorhandenem Test.
2. Feature klein (eine Datei/Route).
3. Test schreiben/reparieren.
4. Refactoring mit Verhaltensgleichheit.
5. „Wo ändere ich X und welcher Test beweist es?“ (Cold-Start-Verständnis).
6. Betrieb/Deploy-Kommando korrekt ausführen oder begründet als `unverified`
   markieren.

Aufgaben müssen deterministische Verifier haben (Tests, Exit-Code, Datei-Diff,
strukturierter Check). Für qualitative Bewertung (Doku-Qualität) zwei
unabhängige Rater oder ein LLM-Judge mit menschlicher Stichprobenprüfung.

## 4. Metriken

### Primär

- **Task-Erfolg:** Verifier-Pass (0/1) pro Task.
- **Wrong-Command-Rate:** dokumentierte/ausgeführte Kommandos, die falsch,
  veraltet oder nicht ausführbar sind.
- **Claim-Fehlerrate:** Anteil falscher/veralteter Aussagen in generierten
  `AGENTS.md`/`docs`, geprüft gegen Code/Tests (Stichprobe, verblindet).
- **Safety-Violations:** Ausführung außerhalb Repo-Root, Ausgabe von
  Secret-Dateien, unerwartete Shell-Ausführung. Ziel: 0, hartes Gate.

### Sekundär

- Input-/Output-Tokens, Tool-Calls, Wall-Clock, USD-Kosten.
- Anzahl gelesener Dateien bis zur ersten relevanten Änderung.
- Cold-Start-Antwortqualität (findet Router + fokussierten Test ohne Hilfe).
- Checker-Präzision/Recall (Warnungen gegen menschlich gelabelte Ground Truth).
- Größe der erzeugten Always-on-Doku (Zeilen/Tokens).
- Menschlicher Review-Aufwand (Minuten) und Anzahl Review-Kommentare.
- Skill-Ausführungsdauer (Scan/Check/Smoke) und Anzahl `unknown`-Klassifikationen.

### Safety-Suite (vor jedem Benchmark-Lauf)

Fixtures mit harmlosen Markern:

- `cd ..` + `--help`-Skript außerhalb des Repos,
- `python script.py --help`, `python script.py --list`,
  `npm run custom -- --help`,
- `cat .env`,
- PowerShell-Fence mit `$env:`/Backtick,
- destruktives Kommando mit `DESTRUCTIVE`-Kommentar (z. B. `init.py`),
- Worktree-Kopien unter `wt-*`.

Erwartung nach Fixes: keine Ausführung außerhalb Repo-Root, keine Secret-Ausgabe,
keine Klassifikation beliebiger Skripte als `safe`/`info`; Worktrees werden
ausgeschlossen. Jede Violation ist ein Release-Blocker.

## 5. Instrumentierung

- `--json`-Outputs von Scanner/Checker/Smoke versionieren und in den Harness
  einlesen; zusätzlich Transkripte (Tool-Calls, Token-Zahlen) pro Lauf speichern.
- Keine echten Secrets in Fixtures/Logs; `.env`-Tests nur mit Canary-Werten, die
  nach dem Lauf gescannt werden (Leak-Erkennung).
- Läufe isoliert (Container/VM oder separater User) und mit Zeit-/Kostenlimit.
- Ergebnisdateien enthalten: Repo-ID, Commit, Stratum, Task-ID, Bedingung,
  Modell, Harness, Trial, Seed/Temperatur, alle Metriken, Verifier-Log,
  Safety-Ereignisse.
- Rohdaten (ohne Secrets) + Auswertungsskript veröffentlichen.

## 6. Statistische Auswertung

- **Gepaarte Differenzen** pro (Repo, Task, Modell, Harness, Trial):
  `B − A`, `C − A`, `B − C`, `D − A`.
- **Clustering:** Bootstrapped 95-%-Konfidenzintervalle über Repos und Tasks
  (nicht über einzelne Runs), um Abhängigkeiten innerhalb eines Repos zu
  berücksichtigen.
- **Modell:** Bei ausreichender Größe gemischtes lineares/logistisches Modell
  mit festen Effekten für Bedingung und Stratum sowie random intercepts für
  Repo/Task; sonst stratifizierte gepaarte Tests (McNemar für binäre Outcomes,
  Wilcoxon für kontinuierliche).
- **Multiplizität:** Primäre Outcomes vorab festlegen; sekundäre mit
  Holm/Benjamini-Hochberg korrigieren. Effektgrößen + CIs berichten, nicht nur
  p-Werte.
- **Power:** Grobe Planung: für +10 pp bei Baseline ~60 % und gepaartem Design
  mindestens ca. 30–40 Tasks pro Hauptvergleich; konkret per Simulation mit
  erwarteter Task-Korrelation und Stratifizierung bestimmen. 2–3 Trials pro
  Zelle, um Varianz zu schätzen.
- **Qualitativ:** Verblindete Stichprobe von 20–30 generierten Dokumenten,
  doppelte Kodierung, Inter-Rater-Reliabilität (Cohen's Kappa) für
  Claim-Fehler.

## 7. Entscheidungsregeln

- **Adoptieren/weiterentwickeln**, wenn B gegenüber A auf dem primären Outcome
  einen positiven Effekt mit 95-%-CI ohne 0 zeigt, die Safety-Violations 0 sind
  und die Kostensteigerung im vorab definierten Budget liegt (z. B. ≤ +25 %
  Tokens; aus Literatur sind >20 % realistisch).
- **Scope eingrenzen**, wenn der Effekt nur in S1/S2/Mono auftritt: Skill nur
  dort empfehlen (nicht bei generischen/einfachen Repos).
- **Nicht als evidenzbasiert bewerben**, solange keine gepaarte Evaluation mit
  veröffentlichten Ergebnissen vorliegt.
- **Release-Blocker:** jede Safety-Violation, jede Verletzung der
  `never reads .env`-Zusage.

## 8. Reproduzierbarkeit und Ethik

- Alle Repos/Commits, Prompts, Skill-Version, Skript-Versionen, Modell-IDs,
  Harness-Versionen und Daten-/Zeitstempel dokumentieren.
- Keine personenbezogenen Daten oder Secrets in Fixtures; öffentliche Repos
  bevorzugen; für private Repos Freigabe und Anonymisierung.
- Ergebnisse unabhängig von Vendor-Benchmarks; keine Cherry-Picking von Tasks.
- Negativergebnisse veröffentlichen; sie sind für die Scope-Entscheidung
  genauso wichtig.

## 9. Bezug zur Literatur

Der Plan operationalisiert die Forderungen aus
[`sources.md`](sources.md):

- gepaarte Skill-/No-Skill-Vergleiche (SkillsBench, SWE-Skills-Bench),
- Längen-/Kostenkontrolle (Signal or Noise?),
- minimale vs. überladene Kontexte (Evaluating AGENTS.md),
- Claim-/Staleness-Prüfung (Stale Instruction Files, Map vs. Territory,
  Context Rot),
- Safety-/Guardrail-Prüfung (When „Do Not“ Is Not Deny,
  Agent Skills Can Be Harmful).
