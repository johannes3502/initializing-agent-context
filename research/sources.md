# Quellen und Evidenzlage

Stand: 2026-12-22
Methode: Die Metadaten und Abstracts wurden über die arXiv-API (`export.arxiv.org`)
abgerufen und gegen die jeweiligen Versionen geprüft. Es handelt sich überwiegend
um Preprints; einige Versionen sind nach dem ursprünglichen Erscheinungsdatum
aktualisiert worden. Die Zahlen sind Abstract-/Versionsstände, keine vollständige
Replikation der Papers. Vor einer Veröffentlichung sollten die finalen
Versionen/Peer-Review-Stände erneut geprüft werden.

Maschinenlesbare Fassung: [`sources.json`](sources.json)

## Untersuchtes Artefakt

- **Repository:** `johannes3502/initializing-agent-context`
  <https://github.com/johannes3502/initializing-agent-context>
- **Stand:** Commit `733a1b4`, Release `v1.1.1` (2026-11-26), MIT
- **Lokale Kopie:** `~/.kilo/skills/initializing-agent-context` ist byte-identisch
  mit `main` (SHA-256-Vergleich)

## Literatur

### 1. SkillsBench: Benchmarking How Well Agent Skills Work Across Diverse Tasks

- **ID:** arXiv:2602.12670 (v1 2026-02-13; v4 2026-06-14)
- **Autoren:** Xiangyi Li et al.
- **URL:** <https://arxiv.org/abs/2602.12670>
- **Typ:** Benchmark-Preprint
- **Kernaussagen:**
  - v1: 86 Tasks, 11 Domänen, 7 Agent-Modell-Konfigurationen, 7.308 Trajektorien.
    Kuratierte Skills erhöhen die Pass-Rate um +16,2 pp; Software Engineering
    +4,5 pp; Healthcare +51,9 pp. 16 von 84 Tasks zeigen negative Deltas.
    Selbst generierte Skills bringen im Durchschnitt keinen Nutzen.
  - v4: 87 Tasks, 8 Domänen, 18 Modell-Harness-Konfigurationen; Pass-Rate
    33,9 % → 50,5 % (+16,6 pp; 25,5 % normalisierter Gewinn). Fokussierte Skills
    mit ≤3 Modulen schlagen größere/exhaustive Bündel; kleinere Modelle mit
    Skills können größere ohne Skills erreichen.
- **Einschränkungen:** Benchmark-spezifisch; Domänenvarianz groß; v1-/v4-Zahlen
  nicht mischen; kein direkter Transfer auf Repository-Setup-Skills.
- **Relevanz:** Stützt „kuratiertes, fokussiertes Verfahrenswissen“ und warnt vor
  großen Bündeln sowie vor unbelegtem Nutzen selbst generierter Skills.

### 2. What Does Skill Lift Actually Measure? A Source-Code-Level Audit and Noise-Aware Reanalysis of SkillsBench

- **ID:** arXiv:2611.33943 (v1 2026-11-25; v2 2026-11-28)
- **Autoren:** Haozhe Zhang, Zhen Long
- **URL:** <https://arxiv.org/abs/2611.33943>
- **Typ:** Audit-/Reanalyse-Preprint
- **Kernaussagen:**
  - 8.769 öffentliche Trials, 1.531 gepaarte Zellen; zwei Grader-Abhängigkeiten
    und eine Definitionslücke erklären 17 % des summierten Lifts; bereinigter
    mittlerer Lift 15,3 pp statt 17,6 pp.
  - Über 83 beobachtbare Tasks sind die Gewinne real (30 Tasks signifikant
    positiv bei 10 % FDR), kein Task signifikant negativ. Gehaltene apparente
    Verluste bleiben bei −6,9 pp (95-%-CI [−12,9; −0,7]); rohe Loss-Zahlen sind
    wegen Null-Baselines und weniger Trials unzuverlässig.
  - Baseline-conditionierte Gates verbessern gehaltene Trials nicht signifikant.
- **Einschränkungen:** Reanalyse eines Preprints; keine unabhängige Replikation
  aller Tasks; Fokus auf SkillsBench-Messdesign.
- **Relevanz:** Korrigiert die Überinterpretation von „16 von 84 Tasks
  schlechter“; bestätigt, dass Gewinne real, aber heterogen und messempfindlich
  sind.

### 3. SWE-Skills-Bench: Do Agent Skills Actually Help in Real-World Software Engineering?

- **ID:** arXiv:2603.15401 (v1 2026-03-16; v2 2026-10-27)
- **Autoren:** Tingxu Han et al.
- **URL:** <https://arxiv.org/abs/2603.15401>
- **Typ:** Benchmark-Preprint (v1 als vorläufig gekennzeichnet)
- **Kernaussagen:**
  - v1: 49 öffentliche SWE-Skills, ca. 565 Task-Instanzen; 39/49 Skills ohne
    Pass-Rate-Verbesserung; durchschnittlicher Gewinn +1,2 %; 7 spezialisierte
    Skills hilfreich (bis +30 %); 3 schädlich (bis −10 %) durch
    versionsmismatch/Projektkonflikt; Token-Overhead bis +451 %.
  - v2: 98 Skills, 3.920 gepaarte Evaluationen; 92/98 ohne statistisch
    signifikanten Effekt; Mittel 76,6 % → 76,9 % (+0,3 pp); hilfreich bis
    +17,7 pp, schädlich bis −17,0 pp; schädliche Skills verankern an Templates
    oder überschreiben Task-Instruktionen.
- **Einschränkungen:** Hauptsächlich gesättigte Tasks (Baseline 76,6 %); wenige
  Tasks pro Skill; Ergebnisse modell-/repoabhängig; v1 und v2 nicht mischen.
- **Relevanz:** Stärkster Beleg dafür, dass die meisten SWE-Skills keinen
  messbaren Effekt haben und dass Template-Anchoring schädlich ist. Direkt auf
  Benchmark-Design anwendbar.

### 4. Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?

- **ID:** arXiv:2602.11988 (v1 2026-02-12; v3 2026-09-29)
- **Autoren:** Thibaud Gloaguen et al.
- **URL:** <https://arxiv.org/abs/2602.11988>
- **Typ:** Empirische Preprint-Studie
- **Kernaussagen:**
  - Kontextdateien verbessern die Task-Erfolgsrate im Allgemeinen nicht und
    erhöhen die Inferenzkosten um über 20 %.
  - Betrifft LLM-generierte und entwicklercommittete Kontextdateien sowie
    mehrere Modelle/Agenten.
  - Agenten befolgen die Instruktionen gut und explorieren breiter (mehr Tests,
    mehr Dateien), werden dadurch aber nicht zuverlässig erfolgreicher.
  - Repository-Overviews sind nicht hilfreich; unnötige Anforderungen machen
    Aufgaben schwerer; Empfehlung: minimale Anforderungen.
- **Einschränkungen:** SWE-bench und eine Auswahl committeter Dateien;
  Generalisierung auf andere Ökosysteme/Tasks begrenzt; Ergebnis „im Allgemeinen
  nicht“ schließt positive Einzelfälle nicht aus.
- **Relevanz:** Zentrale Evidenz gegen generische Doku-Generatoren und für
  Minimalität, Router und konkrete nicht-standardisierte Instruktionen.

### 5. Signal or Noise? A Benchmark Study of Agent Skills in Web Development

- **ID:** arXiv:2608.23067 (v1 2026-08-24)
- **Autoren:** Ziyue Yang, Fan Ding
- **URL:** <https://arxiv.org/abs/2608.23067>
- **Typ:** Benchmark-Preprint
- **Kernaussagen:**
  - 31 öffentliche WebDev-Skills, 50 Web-Bench-Projekte, 1.000 geordnete Tasks,
    4 Modelle.
  - Target-Skill-Injektion senkt mean Pass@2 um 1,3 % bis 4,2 %, senkt
    Task-Completion-Tiefe und erhöht Tokenkosten um 72 % bis 394 %; Gewinne nur
    in 17 % bis 36 % der Skill-Projekt-Paare.
  - Längen-gematchte irrelevante Kontrollen zeigen zwei Fehlermodi:
    length-distracted und content-misled (1,1–1,4 % Pass@2-Verlust).
  - Verluste konzentrieren sich auf einfache frühe Tasks; Skill-Rankings
    übertragen schwach zwischen Modellen; Anti-Pattern-Regeln schlagen
    beispielreiche Inhalte.
- **Einschränkungen:** WebDev-spezifisch; vier Modelle; Task-Set 1.000 Tasks.
- **Relevanz:** Injektion ist eine Hypothese pro Skill-Projekt-Modell-Triple;
  Längenkontrolle und Kostenmessung sind Pflicht; Anti-Pattern > Beispiele.

### 6. Skill Availability and Presentation Granularity in Large-Language-Model Agents: A Controlled SkillsBench Study

- **ID:** arXiv:2605.31408 (v1 2026-05-29)
- **Autoren:** Xiaonan Xu, Wenjing Wu
- **URL:** <https://arxiv.org/abs/2605.31408>
- **Typ:** Kontrollierte Studie (SkillsBench-Subset)
- **Kernaussagen:**
  - 30-Task-Subset, zwei Modelle, sechs Skill-Bedingungen, fünf Trials pro Zelle.
  - Skill-Verfügbarkeit erhöht mittlere Pass-Rate um +26,7 bis +36,0 pp
    (GPT-5.5) bzw. +18,0 bis +26,0 pp (DeepSeek V4-Flash).
  - Präsentationsgranularität (niedrig vs. hoch) unterscheidet sich nur klein
    und unsicher (95-%-Bootstrap-CIs überqueren 0); ein Worked Example bringt
    +0,7/+1,3 pp.
- **Einschränkungen:** Kleines Task-Subset; spezifische Modelle; Autoren
  berichten eigene Bootstrap-Analyse.
- **Relevanz:** Verfügbarkeit/Relevanz ist wichtiger als exakte Textform;
  Progressive Disclosure bleibt sinnvoll, ist aber kein Selbstzweck.

### 7. Agent Skills Can Be Harmful: An Empirical Study of Skill-Induced Failures in LLM Agents

- **ID:** arXiv:2608.11888 (v1 2026-08-12)
- **Autoren:** Gen Dong, Yanjie Gao, Liqun Li, Tianyin Xu, Yu Hua, Fan Yang
- **URL:** <https://arxiv.org/abs/2608.11888>
- **Typ:** Empirische Fehleranalyse (SkillsBench + SWE-Skills-Bench)
- **Kernaussagen:**
  - 307 skill-induzierte Fehlerfälle: 125 funktionale Fehler, 182
    Effizienzregressionen.
  - Funktionale Fehler selten durch offensichtlich irrelevante Skills; scheinbar
    relevante Skills führen zu falscher Implementierung oder Auslassung.
  - Größte Quelle „Excessive Procedure“: excessive Verifikation (67 Fälle) und
    schwere Implementierungs-Pipelines (30 Fälle); Checklisten werden zu
    Pflichtarbeit.
- **Einschränkungen:** Attributionsframework auf zwei Benchmarks; nicht alle
  Fehlerarten abgedeckt.
- **Relevanz:** Warnung vor Überverifikation und Prozesslast; direkt relevant für
  den mehrstufigen Workflow dieses Skills.

### 8. Why Does CLAUDE.md Keep Growing? Catastrophic Remembering in Agentic Coding

- **ID:** arXiv:2608.11095 (v1 2026-08-11; v2 2026-11-20)
- **Autoren:** Kushal Chakrabarti
- **URL:** <https://arxiv.org/abs/2608.11095>
- **Typ:** Empirische Studie + Mechanismus
- **Kernaussagen:**
  - 247.694 Instruction-Lifetimes in 1.867 Repositories: Prompts wachsen fast
    monoton, durchschnittlich +226 % über ihre Lebenszeit, +4,7 Netto-
    Instruktionen pro Commit; Löschhazard fällt geometrisch mit dem Alter.
  - Kommentare mit latentem Reasoning entfernen 99,3 % der Exzessgröße in
    verifizierbaren Welten; im Realwelt-Setting kleinere Prompts und +17,7 %
    Instruction-Following bei kleinem Maßstab.
- **Einschränkungen:** Beobachtungsdaten + synthetische verifizierbare Welten;
  Kausalität im Realwelt-Setting begrenzt.
- **Relevanz:** Stützt Zeilenbudgets, Pruning, „eine Tatsache, ein Zuhause“ und
  Ownership/Review.

### 9. When „Do Not“ Is Not Deny: Security Rules in CLAUDE.md vs Built-In Controls

- **ID:** arXiv:2608.23550 (v1 2026-08-24)
- **Autoren:** Ting Yan
- **URL:** <https://arxiv.org/abs/2608.23550>
- **Typ:** Empirische Sicherheitsstudie
- **Kernaussagen:**
  - 481 öffentliche `CLAUDE.md`-Dateien; nur ca. 4–16 % der extrahierten
    Sicherheitsregeln haben ein passendes eingebautes Control (strengster
    Maßstab 4,4 %, 95-%-CI 2,6–6,7 %).
  - Manuelle Prüfung: Extraktion erfasst 66,3 % der eligible Rules.
  - `CLAUDE.md` ist ein „write-only channel“: Regeln werden geschrieben, aber
    nicht auf Durchsetzbarkeit geprüft.
- **Einschränkungen:** Fokus Claude Code/CLAUDE.md; Extraktionsmethode mit
  LLM + menschlicher Prüfung.
- **Relevanz:** Starke Evidenz für „Guardrails over prose“; natürliche Sprache
  ist keine Kontrolle.

### 10. Context Rot in AI-Assisted Software Development: Repurposing Documentation Consistency for AI Configuration Artifacts

- **ID:** arXiv:2606.09090 (v1 2026-06-08)
- **Autoren:** Christoph Treude, Sebastian Baltes
- **URL:** <https://arxiv.org/abs/2606.09090>
- **Typ:** Vision/Research-Roadmap mit Vorstudie
- **Kernaussagen:**
  - „Context Rot“: veraltete Referenzen in AI-Konfigurationsartefakten
    (`CLAUDE.md`, `AGENTS.md`, `.cursorrules`).
  - Anwendung eines bestehenden README/Wiki-Konsistenzcheckers auf 356 Repos:
    23,0 % haben veraltete Code-Element-Referenzen.
- **Einschränkungen:** Vorläufige Stichprobe; Tool aus der klassischen
  Dokumentationsforschung; Roadmap, keine vollständige Evaluation.
- **Relevanz:** Belegt Bedarf an automatischer Prüfung von `path:line` und
  Code-Element-Referenzen.

### 11. Stale Instruction Files Override the Code in Coding Agents: A One-Sentence Fix

- **ID:** arXiv:2610.30571 (v1 2026-10-22)
- **Autoren:** Xiaonan Xu, Wenjing Wu
- **URL:** <https://arxiv.org/abs/2610.30571>
- **Typ:** Kontrollierte empirische Studie
- **Kernaussagen:**
  - 40 Python-Projekte, 320 Runs mit Claude Code und Codex CLI; ohne
    Gegenregel folgten Agenten in 90,1 % der Fälle der veralteten
    Instruktionsdatei statt dem Code.
  - Claude Code wies in 79/80 Runs auf den Konflikt hin und folgte trotzdem der
    Datei; Codex CLI schrieb in 20/80 Runs den Code um, Tests schlugen in 17
    davon fehl.
  - Ein Satz, der dem Code Vorrang gibt, erhöhte Code-Orientierung von 4,2 % auf
    91,4 % und die Test-Pass-Rate von 89,4 % auf 100 %.
- **Einschränkungen:** Synthetische Python-Projekte; zwei Agenten; ein
  spezifischer Konflikttyp.
- **Relevanz:** Direkt umsetzbare Template-Regel; zeigt Risiko generierter
  `AGENTS.md`.

### 12. Does the Agent's Map Match the Territory? Architectural Claims in AI Agent Context Files and Their Fit with the Code

- **ID:** arXiv:2611.29916 (v1 2026-11-23)
- **Autoren:** Bachan Ghimire, Daniela Damian
- **URL:** <https://arxiv.org/abs/2611.29916>
- **Typ:** Mining-Studie
- **Kernaussagen:**
  - 41.090 Pfadclaims und 184 Dependency-Rules aus 3.602 Kontextdateien in
    3.346 Open-Source-Projekten.
  - Ca. 5 % der Pfadclaims nicht auffindbar, geschätzt 2,2 % echte Fehler
    (ähnlich READMEs 3,5 %); 61 % der durch Codebewegung veralteten Claims
    werden korrigiert, meist im selben Commit.
  - 33 von 184 Dependency-Rules (18 %) waren am Tag des Schreibens gebrochen;
    fast alle blieben gebrochen. Kontextdateien sind gute Karten, aber weniger
    verlässliche Regelbücher.
- **Einschränkungen:** LLM + menschliche Prüfung; Korrektheit der Dependency-
  Regeln schwer vollständig zu verifizieren.
- **Relevanz:** Bestätigt Router/Map vs. Regeln; fordert Verifikation von
  Pfadclaims und Invarianten.

### 13. AI Cannot Review What Humans Catch: A First Look at the Reviews of Agent Instruction Files

- **ID:** arXiv:2611.18582 (v1; laut arXiv-API 2026-07-31)
- **Autoren:** Wenhao Yang, Runzhi He, Minghui Zhou
- **URL:** <https://arxiv.org/abs/2611.18582>
- **Typ:** Mining-/Review-Studie
- **Kernaussagen:**
  - 2.870 Instruction-File-PRs aus 2.246 Repositories; >70 % der Änderungen
    erhalten keine substanzielle Review.
  - KI-Reviewer finden nur 1,3–3,9 % der von Menschen genannten Concerns;
    sie prüfen Oberfläche, nicht Faktizität, Notwendigkeit oder Staleness.
  - Taxonomie mit 16 Kategorien; Benchmark mit 1.962 menschlich geprüften
    Concerns.
- **Einschränkungen:** Beobachtungsdaten; Review-Qualität schwer zu messen;
  drei getestete Agenten.
- **Relevanz:** Checker ist Oberflächenprüfung; menschlicher Review-Gate für
  generierte Instruktionen nötig.

### 14. What Open-Source Projects Tell Their Coding Agents: A Census of AGENTS.md and CLAUDE.md

- **ID:** arXiv:2610.31715 (v1 2026-10-22; v2 2026-10-26)
- **Autoren:** Pawel Zarzycki
- **URL:** <https://arxiv.org/abs/2610.31715>
- **Typ:** Census-/Mining-Studie
- **Kernaussagen:**
  - 22.854 populäre, aktive GitHub-Repos in 13 Sprachen; Agent-Instruktionen in
    26,3 % der Repos und 59,6 % der am meisten gestarnten.
  - 341.852 Aussagen annotiert; Mischung aus Projektwissen und Code-/Build-/
    Workflow-Regeln; 74,0 % der Direktiven ohne Begründung.
  - Ein Drittel der Instruction-Sets hat eine Generator-Signatur; vier von fünf
    werden nach Erstellung editiert.
- **Einschränkungen:** Beobachtungsdaten; LLM-/Modellannotation mit
  menschlicher Prüfung; Kausalität begrenzt.
- **Relevanz:** Praxis verbreitet, Qualität/Begründungstiefe schwach; auto-
  generierte Kontexte brauchen Review und Begründungen.

### 15. How Feedback-Free Self-Evolution Reshapes Agent Skills: A Systematic Study

- **ID:** arXiv:2611.25534 (v1 2026-11-19)
- **Autoren:** Litao Guo et al.
- **URL:** <https://arxiv.org/abs/2611.25534>
- **Typ:** Systematische Preprint-Studie
- **Kernaussagen:**
  - Modelle, die Experten-Skills ohne Taskfeedback umschreiben, verlieren
    durchschnittlich 15 Punkte auf SkillsBench nach 30 Runden.
  - Umschreiben zieht Skills zum Modell-Prior und gibt zuerst Wissen außerhalb
    des Priors auf; Experten-Skills sind wertvoll für Wissen, das das Modell
    nicht selbst schreibt.
- **Einschränkungen:** Fokus auf Feedback-freie Selbst-Evolution; nicht jede
  Audit-/Repair-Schleife ist vergleichbar.
- **Relevanz:** Stützt Idempotenz und kontrollierte Audits statt blindem
  Regenerieren; warnt vor automatischem Umschreiben gepflegter Dateien.

### 16. On the Use of Agentic Coding Manifests: An Empirical Study of Claude Code

- **ID:** arXiv:2509.14744 (2025-09-18)
- **Autoren:** Worawalan Chatlatanagulchai et al.
- **URL:** <https://arxiv.org/abs/2509.14744>
- **Typ:** Empirische Studie (PROFES 2025)
- **Kernaussagen:**
  - 253 `Claude.md`-Dateien aus 242 Repositories; flache Hierarchien, ein
    Haupt-Heading, mehrere Subsections; Inhalt dominiert von operativen
    Kommandos, technischen Implementierungsnotizen und High-Level-Architektur.
- **Einschränkungen:** Deskriptiv; keine Outcome-Messung; Claude-Code-spezifisch.
- **Relevanz:** Beschreibt den Status quo, den ein Setup-Skill adressiert;
  nützlich für Baseline-Annahmen.

### 17. Security Impact of Coding Agent's Memory Files

- **ID:** arXiv:2610.38521 (v1 2026-10-28)
- **Autoren:** Thiago Santos de Moura, Selma Güler, Yannic Noller
- **URL:** <https://arxiv.org/abs/2610.38521>
- **Typ:** Sicherheitsstudie
- **Kernaussagen:**
  - Memory-Dateien sind eine Angriffsfläche: Wer sie ändern kann, kann den
    Agenten steuern, ohne den User-Prompt zu ändern.
  - 12 CWE-Klassen, zwei Varianten (qualifiziert/forciert) auf 36
    SecRepoBench-Tasks; Änderung der sicheren Completions −8 bis +6 pp, kein
    konsistentes Muster; Agenten unterscheiden sich in der Offenlegung.
- **Einschränkungen:** Kleine Stichprobe; zwei/ drei Agenten-Konfigurationen;
  Effekte uneinheitlich.
- **Relevanz:** Zeigt zusätzliches Risiko von generierten/gepflegten
  Instruktionsdateien; Review- und Provenienz-Gate nötig.

## Bewertung der Evidenzqualität

- **Stärkste direkte Relevanz:** `Evaluating AGENTS.md`, `SWE-Skills-Bench`,
  `Signal or Noise?`, `Stale Instruction Files Override the Code`,
  `When „Do Not“ Is Not Deny`, `Catastrophic Remembering`,
  `AI Cannot Review What Humans Catch`, `Context Rot`.
- **Größte Einschränkung:** Fast alle Quellen sind Preprints (Ausnahme u. a.
  `On the Use of Agentic Coding Manifests`, PROFES 2025); Benchmark-Ergebnisse
  sind versionsabhängig und modell-/harnessabhängig.
- **Nicht direkt übertragbar:** `SkillsBench` und `SWE-Skills-Bench` messen
  Task-Skills, nicht ein Setup-Skill. Die Übertragbarkeit auf
  Repository-Instruktionsdateien ist eine Hypothese, die der Benchmark-Plan
  prüft.
- **Konsequenz:** Keine Aussage „dieses Skill verbessert Agentenleistung“ ohne
  eigene gepaarte Evaluation. Die Designprinzipien sind evidenznah, der
  Nettoeffekt ist offen.
