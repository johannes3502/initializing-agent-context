# Skill Review: `initializing-agent-context` v1.1.1

Stand: 2026-12-22
Gegenstand: `johannes3502/initializing-agent-context`, Commit `733a1b4`
Quellen: [`sources.md`](sources.md), [`sources.json`](sources.json)
Architektur: [`architecture-review.md`](architecture-review.md)

## 1. Was das Skill ist

`initializing-agent-context` ist kein Dokumentationsgenerator, sondern ein
Setup- und Audit-Skill für Agenten-Kontext in Repositorys. Der Kern besteht aus:

- `SKILL.md` (426 Zeilen): Workflow mit Phasen 0–6, Modi `bootstrap`,
  `archaeology`, `adopt`, `audit`, `repair`, Qualitätsgates und
  Output-Vertrag.
- `scripts/scan_repo.py` (1.151 Zeilen): read-only Inventar (State, Units,
  Stacks, Manifests, deklarierte/empfohlene Kommandos, Entry Points, Tests, CI,
  Deploy, DB, Env-Dateinamen, Hazards).
- `scripts/check_agent_docs.py` (555 Zeilen): Links, Anker, Pflichtabschnitte,
  Größenbudgets, Ownership/Review-Daten, volatile Zahlen, Mojibake, optionale
  Duplikaterkennung und Index-Coverage.
- `scripts/smoke_commands.py` (422 Zeilen): Extraktion dokumentierter
  Shell-Kommandos, Klassifikation und optionale Ausführung.
- References (State-/Discovery-Dokus, Stack-Profile), Templates, 11 Unit-Tests,
  CI-Matrix über Windows/macOS/Linux × Python 3.10/3.12/3.13.

Die Designprinzipien in `SKILL.md` sind bereits bemerkenswert evidenznah:
Router statt Handbuch, minimale Anforderungen, „eine Tatsache, ein Zuhause“,
Evidenzklassen, Guardrails-over-Prose, Idempotenz, Wartungsvertrag.

## 2. Forschungsstand: verifizierte Quellen und Korrekturen

Die von ChatGPT genannten Studien existieren; die Abstracts wurden über die
arXiv-API geprüft. Mehrere Zahlen stammen jedoch aus frühen Versionen und sind
inzwischen aktualisiert. Die vollständige annotierte Bibliographie steht in
[`sources.md`](sources.md).

| Studie | Kernbefund (verifiziert) | Relevanz |
|---|---|---|
| SkillsBench (`arXiv:2602.12670`) | v1: 86 Tasks, 11 Domänen, 7 Konfigurationen, 7.308 Trajektorien, +16,2 pp; v4: 87 Tasks, 8 Domänen, 18 Konfigurationen, +16,6 pp; fokussierte Skills (≤3 Module) schlagen große Bündel; selbst generierte Skills im Schnitt ohne Nutzen | Kuratiertes Verfahrenswissen kann helfen, aber domänen- und konfigurationsabhängig; große Bündel meiden |
| SkillsBench-Reanalyse (`arXiv:2611.33943`) | Lift real, 30 Tasks signifikant positiv, kein Task signifikant negativ; rohe Loss-Zahlen unzuverlässig; gehaltene apparente Verluste −6,9 pp; Grader-Abhängigkeiten und Platzhalter-Skills verzerren Teile des Lifts | „16 von 84 Tasks schlechter“ ist kein robuster Einzelbefund mehr |
| SWE-Skills-Bench (`arXiv:2603.15401`) | v1: 49 Skills, ca. 565 Tasks, 39/49 ohne Verbesserung, Mittel +1,2 %, 3 schädlich bis −10 %; v2: 98 Skills, 3.920 gepaarte Evaluationen, 92/98 ohne signifikanten Effekt, Mittel 76,6 % → 76,9 % (+0,3 pp), hilfreich bis +17,7, schädlich bis −17,0 | Die meisten SWE-Skills haben keinen messbaren Effekt; schädliche Skills verankern an Templates oder widersprechen der Projektversion |
| Evaluating AGENTS.md (`arXiv:2602.11988`) | Kontextdateien verbessern Task-Erfolg im Allgemeinen nicht, +>20 % Inferenzkosten; Instruktionen werden befolgt, Repository-Overviews nicht hilfreich; unnötige Anforderungen erschweren Tasks; betrifft LLM-generierte und entwicklercommittete Dateien | Bestätigt „kein Dokumentationsgenerator“ und Minimalitätsprinzip; widerspricht unbelegten Erfolgsbehauptungen |
| Signal or Noise? (`arXiv:2608.23067`) | 31 Skills, 50 Projekte, 1.000 Tasks, 4 Modelle: Pass@2 −1,3 bis −4,2 %, Tokenkosten +72–394 %, Gewinn in 17–36 % der Paare; modellabhängig; Anti-Pattern-Regeln besser als beispielreiche Texte | Skill-Injektion ist eine Hypothese pro Projekt/Modell; Kosten und Modellabhängigkeit messen |
| Skill Availability/Granularity (`arXiv:2605.31408`) | Verfügbarkeit +18 bis +36 pp; Granularitätsunterschiede klein, unsicher und modellabhängig | Progressive Disclosure sinnvoll; Verfügbarkeit und Relevanz wichtiger als exakte Präsentation |
| Agent Skills Can Be Harmful (`arXiv:2608.11888`) | 307 skill-induzierte Fehlerfälle; 125 funktional, 182 Effizienzregressionen; dominante Ursachen: exzessive Verifikation und schwere Implementierungs-Pipelines | Prozesslast dieses Skills aktiv gegenprüfen; Überverifikation vermeiden |
| Catastrophic Remembering (`arXiv:2608.11095`) | Agenten-Prompts wachsen fast monoton (+226 %); Löschen riskant; Kommentare mit latentem Reasoning reduzieren Exzessgröße | Stützt Zeilenbudgets, Pruning, Ownership/Review |
| When „Do Not“ Is Not Deny (`arXiv:2608.23550`) | Nur ca. 4–16 % der Sicherheitsregeln in `CLAUDE.md` haben passende eingebaute Controls | Stützt „Guardrails over prose“ stark |
| Stale Instruction Files Override the Code (`arXiv:2610.30571`) | 90,1 % folgten der veralteten Datei statt dem Code; ein Präzedenzsatz erhöhte Code-Orientierung von 4,2 % auf 91,4 % | Generierte `AGENTS.md` braucht explizite Regel „Code/Tests schlagen Doku“ |
| Does the Map Match the Territory? (`arXiv:2611.29916`) | 2,2 % echte Pfadfehler; 18 % der Dependency-Regeln am Tag des Schreibens gebrochen; gute Karten, schlechte Regelbücher | `path:line` und Invarianten verifizieren; `inferred`/`unknown` nicht als Regeln in den Router |
| Context Rot (`arXiv:2606.09090`) | Veraltete Code-Element-Referenzen in 23 % von 356 Repos; klassische Doku-Konsistenz-Tools können das erkennen | Automatische Referenzprüfung ergänzen |
| AI Cannot Review What Humans Catch (`arXiv:2611.18582`) | >70 % der Instruktionsdatei-Änderungen ohne substanzielle Review; KI-Reviewer finden nur 1,3–3,9 % der menschlichen Concerns | Checker ist Oberflächenprüfung; menschlicher Review-Gate nötig |
| Census of AGENTS.md/CLAUDE.md (`arXiv:2610.31715`) | 26,3 % der Repos, 59,6 % der Top-Repos; 341.852 Aussagen; 74 % der Direktiven ohne Begründung; ein Drittel mit Generator-Signatur; vier von fünf danach editiert | Praxis verbreitet, Qualität/Begründung schwach; generierte Kontexte brauchen Review |

**Einordnung:** Die Quellen sind überwiegend Preprints, teils mit mehreren
Versionen. Keine Studie untersucht genau dieses Skill. Die Evidenz sagt nicht
„Skills funktionieren nicht“, sondern:

1. Nutzen hängt stark von Domäne, Modell, Harness und Projekt ab.
2. Fokussierte, verifizierte, projektspezifische Instruktionen können helfen.
3. Große, generische Übersichten und unnötige Anforderungen helfen oft nicht.
4. Veraltete oder falsche Instruktionen sind aktiv schädlich.
5. Gepaarte Evaluation ist nötig.

**Korrekturen zu ChatGPT:**

- Die Zahlen zu SkillsBench und SWE-Skills-Bench sind größtenteils frühe
  Versionen; die aktuellen Versionen sind teils deutlich größer und
  ernüchternder. „16 von 84 Tasks schlechter“ ist nach der Reanalyse nicht
  robust.
- `Evaluating AGENTS.md` betrifft sowohl LLM-generierte als auch
  entwicklercommittete Dateien, nicht nur automatisch generierte.
- ChatGPT hat die konkrete Implementierung nicht gekannt. Das Skill ist bereits
  evidenznäher als ein generischer Generator (Minimalität, Evidenzklassen,
  Guardrails, Idempotenz, Read-only-Scanner, Checks).
- Der Vorschlag zweier getrennter Skills (Agent-Context vs. Human-Context) ist
  eine sinnvolle Produktidee, aber kein Mangel dieses Skills. Das Skill ist
  ausdrücklich Agent-Context und kein Human-Onboarding-Tool.

## 3. Bewertung nach Kriterien

| Kriterium | Note | Begründung |
|---|---:|---|
| Kürze / Progressive Disclosure | 6,5/10 | References gut ausgelagert; `SKILL.md` mit 426 Zeilen und Redundanzen zu lang; kein Lite-Pfad |
| Verifikation / Automatisierung | 5/10 | Gute prozedurale Gates, aber Checker prüft keine Evidenz/Kommandos; zwei Anker-Bugs; Smoke-Klassifikation unsicher |
| Aktualität / Wartung | 7,5/10 | Ownership, Review-Daten, Idempotenz, Pruning, Context-Rot-Bewusstsein; semantische Staleness wird nicht erkannt |
| Architekturverständnis | 7/10 | Gute Inventarisierung von Units, Entry Points, Manifests, Tests, CI, Deploy, Hazards; heuristisch, kein Datenfluss/Abhängigkeitsgraph |
| Halluzinationskontrolle | 7,5/10 | Sehr gute Evidenzklassen und `unknown`-Regel; aber keine Präzedenzregel „Code schlägt Datei“ in den Templates |
| Tool-Kompatibilität | 7/10 | `AGENTS.md`, Kilo/Claude-Pfade, zero dependencies, Cross-OS-Skripte; Smoke ignoriert PowerShell/Fence-Shell |
| Evaluation | 2/10 | Keine Wirksamkeits-/Kostenevaluation; 11 Unit-Tests + Dogfooding + qualitativer Cold-Start |
| Sicherheit | 4/10 | Scanner/Checker read-only und gut; Smoke-Runner mit CWD-Escape, Safe-Flag-Bypass, `.env`-Pfad; Doku teils zu absolut |
| Codequalität | 6,5/10 | Lesbar, stdlib-only, klare Struktur; Tests zu dünn, Bugs, Shell-Annahmen |
| **Gesamt** | **ca. 6,5/10** | **Konzeptionell stark, praktisch noch nicht ausreichend gehärtet oder evaluiert** |

## 4. Konkrete Befunde

### P0: Sicherheit im Smoke-Runner

`smoke_commands.py` extrahiert, klassifiziert und führt optional Kommandos aus
Dokumenten aus. Die Klassifikation ist heuristisch und lässt sich mit
alltäglichen Mustern umgehen. In temporären Fixtures mit harmlosen
Marker-Skripten reproduziert:

1. **CWD-Escape über `..`**

   ```bash
   cd ..
   python marker.py --help
   ```

   `classify` (`scripts/smoke_commands.py:254-255`) prüft nur, ob `cwd` mit `/`,
   `\` oder Laufwerksbuchstaben beginnt. `normalize_cwd` normalisiert `..` nicht
   gegen das Repository-Root. `run_one` (`:299-306`) führt mit
   `cwd = (root / "..").resolve()` aus. Im Test wurde `marker.py` außerhalb des
   Repos ausgeführt und schrieb dort eine Datei.

2. **Beliebige Skripte über `--help` / `--list` als `safe`**

   `SAFE_FLAG_RE` (`:81-84`) sucht Flags irgendwo im String und stuft danach
   ein (`:282-283`). Dadurch werden

   ```bash
   python script.py --help
   python script.py --list
   npm run custom -- --help
   ```

   als `safe` klassifiziert und von `--run-safe` ausgeführt. Im Test wurde ein
   beliebiges Python-Skript gestartet und schrieb eine Marker-Datei. Das ist ein
   Supply-Chain-/Prompt-Injection-Risiko: Ein fremdes Repo kann solche Zeilen in
   seine `AGENTS.md` schreiben; ein Agent, der `safe` vertraut, führt sie aus.

3. **`.env`-Zugriff über `info`**

   `INFO` enthält `cat ` (`:96-101`). `cat .env` wird als `info` klassifiziert
   und von `--run-safe` mit ausgeführt (auf Unix/macOS; unter Windows scheitert
   es nur zufällig an fehlendem `cat`). Damit ist die Aussage in `SECURITY.md`
   („The skill never reads `.env` contents“) und in `SKILL.md` („never runs
   dangerous ones“) in dieser Konstellation nicht haltbar. Der Scanner hält die
   Zusage ein; der Smoke-Runner kann sie aushebeln.

4. **Shell-Typ wird ignoriert**

   `extract` erkennt Fence-Sprachen, speichert sie aber nicht. `run_one` nutzt
   immer `shell=True`; PowerShell-Blöcke laufen auf Windows über `cmd.exe`.
   Das widerspricht dem plattformübergreifenden Anspruch.

5. **Destruktive Kommandos können `unknown` sein**

   `python db/scripts/init.py` mit Kommentar `# ... (DESTRUCTIVE)` wird im
   jAIwave-Repo als `unknown` klassifiziert, nicht als `dangerous`. Die
   Heuristik sucht nur nach Tokens wie `rm`, `drop`, `deploy` usw. Konservativ
   ist das nur, solange niemand `--run unknown` verwendet.

`SECURITY.md` sagt richtigerweise, die Klassifikation sei „a safety aid, not a
sandbox“, und die Referenzen sagen „review the classification“. Die Benennung
`safe` und der Ablauf „run smoke, review classification, run safe category“
erzeugen aber eine falsche Sicherheitserwartung. Für ein Skill für fremde
Repository-Kontexte ist das ein P0-Problem.

### P1: Checker-Bugs und überzogene Claims

- **Gleichseitige Anker werden nicht geprüft:** `resolve_link` gibt bei
  `target.startswith("#")` sofort `None` zurück (`check_agent_docs.py:240`). Ein
  Link `[fehlt](#does-not-exist)` in derselben Datei wird nicht beanstandet.
- **Duplikat-Anker `-1`, `-2` fehlen:** `anchors()` (`:194-200`) sammelt nur
  einfache GitHub-Slugs. `references/state-audit.md:29-31` behauptet, doppelte
  Überschriften bekämen `-1`, `-2`. Im Test wurde `docs/a.md#setup-1` bei zwei
  „Setup“-Überschriften fälschlich als „missing anchor“ gemeldet.
- **Nur `AGENTS.md` wird inhaltlich geprüft:** `check_agent_file` läuft nur für
  `AGENTS.md` (`:477-478`). `CLAUDE.md`, das das Skill im Adopt-Modus
  respektiert, wird nur auf Links geprüft.
- **Pflichtabschnitte sind global:** `required_sections` gilt für jede
  `AGENTS.md` (`:51-53`, `:344-350`). Im jAIwave-Repo entstehen Warnungen für
  `plans/AGENTS.md`, `tests/AGENTS.md`, `business/AGENTS.md` usw., obwohl
  Kommandos/Ownership dort nicht sinnvoll sind. Das widerspricht dem
  Minimalitätsprinzip und kann zu Boilerplate führen. `--strict` macht jede
  Warnung zum Fehler.
- **Keine Prüfung von Evidenzangaben:** Das Skill fordert `Evidence: path:line`,
  der Checker validiert keine Backtick-Referenzen. `Context Rot` findet
  veraltete Code-Referenzen in 23 % der Repos.
- **Keine Prüfung von Kommandos gegen Manifeste:** `npm run foo` wird nicht
  gegen `package.json`-Scripts geprüft; lokale Skriptpfade nicht gegen
  Dateiexistenz. „Commands must run“ bleibt prozedural.

### P1: Scanner und Worktrees

- `SKIP_DIRS` (`scan_repo.py:45-61`) kennt `nworktree`, `worktrees`,
  `.worktrees`, aber nicht `wt/`. Im jAIwave-Umbrella-Repo wurden Worktree-Kopien
  als eigene Units erkannt; der Checker prüfte 64 `AGENTS.md` mit massenhaft
  falschen Duplikatswarnungen. `git_info` liest `git worktree list --porcelain`
  bereits (`:312-331`), nutzt die Pfade aber nicht zum Ausschluss.
- Die Stack-/Unit-Erkennung ist heuristisch und kein Architektur- oder
  Datenflussverständnis. Das Skill benennt diese Grenze korrekt; der Scanner
  sollte aber als Inventar, nicht als Architekturanalyse verstanden werden.
- `detect_agent_files` zählt auch `SKILL.md` (`:362-384`). Ein Repo mit nur
  einem Skill, aber ohne `AGENTS.md`, landet als S3 („agent files present“).

### P2: Prozesslast und Kürze

`SKILL.md` hat 426 Zeilen. Empty/Undocumented/Monorepo/Docs-only werden sowohl
in „The three hard cases“ als auch in `references/state-*.md` behandelt; Output
Contract und Quality Gates wiederholen Phase 5. Das widerspricht der eigenen
Regel „Minimal viable context“ und der SkillsBench-Erkenntnis, dass fokussierte
Skills große Bündel schlagen.

Der Workflow ist umfangreich (Scope, Inventory mit 10 Lesekategorien, Fact Sheet,
Topologie, Authoring, Guardrails, Smoke, Cold-Start, Handover). Für kleine Repos
kann der Prozessaufwand den Nutzen übersteigen. Es fehlt ein expliziter
Lite-Pfad.

### P2: Evaluation

Es gibt keine Evaluation der Wirksamkeit:

- kein A/B-Vergleich mit/ohne Skill,
- keine Messung von Task-Erfolg, Tokenkosten, Zeit oder Review-Aufwand,
- keine Messung der faktischen Genauigkeit erzeugter Dokumente,
- keine Messung von False Positives des Checkers,
- kein Multi-Repo-/Multi-Modell-/Multi-Harness-Test.

Der Cold-Start-Test ist eine sinnvolle erste qualitative Prüfung, aber nicht
standardisiert, nicht automatisiert und kein Ersatz für eine gepaarte
Evaluation.

### P2: Testabdeckung

11 Tests für 2.128 Zeilen Skriptcode ist dünn:

- `test_scan_repo.py`: ein Test (Fixture liefert JSON, State S3).
- `test_smoke_commands.py`: zwei Tests (15 Klassifikationsfälle, Compound-Skip,
  JSON-Ausgabe).
- `test_check_agent_docs.py`: sieben Tests, überwiegend Fixtures.

Es fehlen Tests für CWD-Escape, Safe-Flag-Bypass, `cat .env`, Worktrees,
Symlinks, PowerShell-Blöcke, leere Repos, Docs-only, Monorepos,
Config-Overrides, doppelte Überschriften, same-file Anker, Unicode-Pfade, große
Repos und ungültige Konfiguration.

## 5. Urteil

Das Skill ist konzeptionell deutlich besser als ein generischer
`AGENTS.md`-Generator. Viele Designentscheidungen sind direkt durch die aktuelle
Evidenz gestützt: Repository-Overviews sind meist nicht hilfreich, fokussierte
Instruktionen und harte Grenzen sind besser, veraltete Instruktionen sind
gefährlich, natürliche Sprache ersetzt keine Durchsetzung.

Als wissenschaftlich belegt kann es dennoch nicht gelten. Es gibt keine Studie
mit diesem Skill, und die generelle Evidenz ist gemischt bis ernüchternd: Die
meisten Skills zeigen in SWE-Benchmarks keinen signifikanten Effekt;
Kontextdateien können Kosten erhöhen und Aufgaben verschlechtern; selbst
generierte Skills sind im Durchschnitt nicht hilfreich.

Der plausible Nutzen liegt nicht darin, „das Modell klüger zu machen“, sondern
einem Agenten in einem nicht-standardisierten Repository die richtigen
Kommandos, Grenzen und Verifikationswege zu geben. Ob das netto etwas bringt,
muss gemessen werden (siehe [`benchmark-plan.md`](benchmark-plan.md)).

## 6. Empfehlungen

**P0 – Sicherheit, vor weiterer Verbreitung:**

1. CWD-Escape schließen: `cwd` in `classify` und `run_one` gegen
   `root.resolve()` prüfen; `..` und Symlink-Ausbrüche ablehnen.
2. Safe-Flag-Klassifikation reparieren: `--help`/`--version`/`--list`/
   `--collect-only` nur für bekannte Tools und echte Tool-Flags akzeptieren,
   nicht bei beliebigen Skriptargumenten.
3. `info` nicht automatisch mit `--run-safe` ausführen; Dateileser nur innerhalb
   des Repos und mit Secret-Denylist, oder aus der automatischen Ausführung
   nehmen. Aussage „never reads `.env`“ entfernen oder technisch durchsetzen.
4. Fence-Sprache speichern und passend ausführen oder nicht unterstützte Shells
   als manuell markieren. Standardmäßig Dry-Run; Ausführung nur mit expliziter
   Bestätigung/Allowlist.
5. Sicherheitsfixtures und Tests für alle Fälle ergänzen; `--run-safe` in
   `--run-reviewed` umbenennen oder ähnlich.

**P1 – Checker und Alltagstauglichkeit:**

6. Anker implementieren: GitHub-Duplikat-Suffixe (`-1`, `-2`) und same-file
   Anker prüfen; `state-audit.md` an die Realität anpassen.
7. Evidenz- und Kommandoprüfung ergänzen: Backtick-`path:line`-Referenzen auf
   Existenz und Zeilenbereich prüfen; `npm run <script>` gegen `package.json`
   validieren; lokale Skriptpfade prüfen.
8. Required Sections pro Pfad/Dateityp konfigurierbar machen (z. B. `plans/**`,
   `tests/**`, docs-only), damit keine Boilerplate entsteht.
9. Präzedenzregel in Templates: „If this file conflicts with code or tests,
   code/tests win; update this file.“
10. `inferred`/`unknown` nicht in Always-on-Regeln: in einen klar markierten
    „Open questions“-Abschnitt oder ins Handover; `verified`-Nachweise an
    `path:line` binden.
11. Worktrees automatisch ausschließen (aus `git worktree list --porcelain`).
12. Tests ausbauen; Ziel: sinnvolle Abdeckung der drei Skripte, nicht nur Happy
    Paths.

**P2 – Evaluation und Fokussierung:**

13. Gepaarte Evaluation A/B/C (plus D: Skill ohne Smoke-Ausführung) nach
    [`benchmark-plan.md`](benchmark-plan.md).
14. `SKILL.md` kürzen und Lite-Pfad ergänzen; Bootstrap- und Audit-Workflow ggf.
    in separate Prozeduren/Skills aufteilen.
15. Human-Context separat denken; dieses Skill nicht mit dieser Erwartung
    überfrachten.
