# Research: `initializing-agent-context`

Stand: 2026-12-22
Untersuchter Stand: `johannes3502/initializing-agent-context`, Commit `733a1b4`,
Release `v1.1.1` (MIT)

> **Hinweis zur Weiterentwicklung:** Diese Research-Dokumente beschreiben die
> Ausgangsversion `v1.1.1`. Die Optimierungen dazu sind in `v1.2.0` umgesetzt
> (siehe `CHANGELOG.md`); die Befunde bleiben als Ausgangsanalyse und
> Benchmark-Grundlage erhalten.

Dieses Verzeichnis enthält die Dokumentation der wissenschaftlichen Einordnung,
die konkrete Code-Review, die Architekturbewertung mit Refactoring-Vorschlägen
und den Benchmark-Plan für das Skill `initializing-agent-context`. Der Skill-Code
selbst bleibt in diesem Branch unverändert; die Änderungen sind reine
Research-/Planungsartefakte.

## Kurzurteil

**Konzeptionell stark, praktisch noch nicht ausreichend gehärtet oder
empirisch belegt.**

- Das Skill ist bereits deutlich näher an der aktuellen Evidenz als ein
  generischer „AGENTS.md-Generator“: Router statt Handbuch, Minimalitätsprinzip,
  Progressive Disclosure, Evidenzklassen (`verified` / `inferred` / `unknown`),
  Guardrails-over-Prose, Idempotenz und Wartungsvertrag.
- Es gibt **keine Evaluation der Wirksamkeit** (kein A/B-Vergleich, keine
  Token-/Kostenmessung, keine Accuracy-Messung der erzeugten Dokumente). Die
  11 Unit-Tests prüfen Skript-Mechanik, nicht Agentenleistung.
- Der Smoke-Runner hat **reproduzierbare Sicherheitslücken** in der
  Klassifikation: CWD-Escape über `cd ..`, beliebige Skripte über
  `--help`/`--list` als `safe`, `.env`-Zugriff über `cat` als `info`.
- Der Checker hat zwei konkrete Anker-Bugs (same-file Anker werden nicht
  geprüft; GitHub-Duplikat-Suffixe werden nicht unterstützt) und prüft weder
  `path:line`-Evidenz noch dokumentierte Kommandos gegen Manifeste.
- Worktrees werden nicht automatisch ausgeschlossen; im jAIwave-Umbrella-Repo
  entstehen dadurch falsche Units und Duplikatswarnungen.
- Die Literaturlage stützt die Designrichtung, aber nicht die Behauptung, dass
  dieses Skill die Agentenleistung verbessert. Das muss gepaart gemessen werden.

## Dokumente

| Dokument | Inhalt |
|---|---|
| [`skill-review-2026-12-22.md`](skill-review-2026-12-22.md) | Vollständige Review: Datenbasis, Forschungsstand, Kriterien, konkrete Befunde mit Reproduktion, Urteil und Empfehlungen |
| [`architecture-review.md`](architecture-review.md) | Bewertung der IST-Architektur des Skills anhand eines abgeleiteten Architekturdiagramms, SOLL-Architektur, Refactorings und strukturelle Optimierungen |
| [`benchmark-plan.md`](benchmark-plan.md) | Gepaarter Evaluationsplan (A/B/C/D), Metriken, Repos, Aufgaben, Sicherheits- und Statistikprotokoll |
| [`sources.md`](sources.md) | Annotierte Quellen mit arXiv-IDs, Versionen, Kernaussagen, Einschränkungen und Relevanz |
| [`sources.json`](sources.json) | Maschinenlesbares Quellenverzeichnis für spätere Benchmark- und Zitier-Pipelines |

## Geprüfte Datenbasis

- Lokale Installation `~/.kilo/skills/initializing-agent-context` ist für
  `SKILL.md`, alle drei Skripte und Stichproben aus References/Templates
  byte-identisch mit `main` (`733a1b4`), geprüft per SHA-256.
- `python -m unittest discover -s tests -v`: **11 Tests, alle grün**.
- `python scripts/check_agent_docs.py --root . --strict`: **0 Fehler, 0 Warnungen**
  auf dem Skill-Repo.
- Scanner/Checker/Smoke auf dem jAIwave-Umbrella-Repo (`C:\Users\Johannes\jAIwave\website_1.0`):
  - Scanner: 19 Units, inklusive Worktree-Kopien unter `wt/`
  - Checker: 64 `AGENTS.md`, 1 Fehler, 66 Warnungen
  - Smoke: 300 Kommandos (Cap), 0 ausgeführt; 192 `unknown`, 14 `test`,
    8 `safe`, 50 `dangerous`
- Kontrollierte Sicherheitstests in temporären Fixtures mit harmlosen
  Marker-Skripten (keine echten Secrets) reproduzierten die drei genannten
  Smoke-Bypässe.

## Interpretation von „Architektur des Diagramms“

`architecture-review.md` bewertet die **aus dem Code abgeleitete IST-Architektur
des Skills** und visualisiert sie als Mermaid-Diagramm (IST und SOLL). Gemeint
ist die Architektur des Skills selbst, nicht das jAIwave-Systemdiagramm in
`server/docs/architecture.md`.

## Nächste Schritte

1. P0-Sicherheitsfixes im Smoke-Runner und gemeinsame Repo-Scope-Logik umsetzen.
2. Checker-Regeln (Anker, Evidenz, Kommandos) und per-Pfad-Konfiguration ergänzen.
3. Templates um die Präzedenzregel „Code und Tests schlagen Doku“ erweitern.
4. Benchmark-Plan aus `benchmark-plan.md` umsetzen und Ergebnisse veröffentlichen.
5. Erst danach über Verbreitung des Skills als „evidenzbasiert“ kommunizieren.
