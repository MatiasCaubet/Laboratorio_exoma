# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

Requirements-engineering stage: there is no source code, build system, linter, or test suite yet, so there are no build/lint/test commands. The work products are requirements artifacts — the **LEL** (Léxico Extendido del Lenguaje) and **Leite scenarios** — for the core system of a central clinical-exome laboratory in La Plata. Update this file once an implementation stack is chosen.

## Context

- Course project for **TTPS Opción E: Taller de Desarrollo de Software Guiado por Requerimientos**, Grupo 4 (Hans Niggli, Matías Caubet, Joaquín Gimenez Ruiz, Luciano Varalli).
- Documentation, artifacts and commit messages are written in Spanish; follow that convention.
- Default branch is `main`; work is merged via merge requests from feature branches.

## Development workflow (mandatory for any code/feature work)

When the user asks to implement a feature or write code, follow this loop using the project subagents in `.claude/agents/`:

1. **Analyze**: invoke `analista-requerimientos` with the requested feature and get the applicable requirements, rules, scope limits and open items before writing any code. If it reports pending decisions (P-xx) that block the feature, ask the user instead of assuming.
2. **Implement** the code according to that analysis.
3. **Review**: invoke `revisor-codigo`, passing the feature request, the full analysis from step 1, and the list of changed files.
4. If the reviewer answers `PENDIENTE DE CONSULTA`, forward its questions to `analista-requerimientos` and send the answers back to the reviewer (continue it with SendMessage) — subagents cannot call each other directly, so the main agent relays.
5. Verdict:
   - `APROBADO` → commit the changes (Spanish message) on a feature branch, never directly on `main`. Do not push unless asked.
   - `NO APROBADO` → fix the blocking findings and go back to step 2/3. After 3 rejected rounds, stop and report to the user.

Report to the user the analysis summary, review rounds, and final verdict.

## Where things are

All project material lives in `Documentación del sistema/`:

- `AGENTS.md` — **the operational instructions for any agent working on requirements. Read it before creating or modifying LEL symbols or scenarios.** It defines source precedence, evidence labels, LEL/Leite formal rules, domain rules that must not be lost, and the pre-delivery validation checklist.
- `DECISIONES.md` — decision log: consolidated decisions (D-xx), risky rules (R-xx), and open questions (P-xx) that must **not** be answered by assumption. Follow its change procedure when recording a correction.
- `CONTEXTO_DOMINIO.md` — quick domain map (actors, end-to-end flow, states, scope). Derived summary only; lowest precedence.
- `LEL_Laboratorio_Exoma_Clinico_v3.1.pdf`, `Analisis_Requerimientos_Laboratorio_Exoma (1).pdf`, `Entrevista_Product Owner.m4a` — primary sources (PDFs readable with the Read tool's `pages` parameter).

The root `AGENTS.md` is empty (git tracks it as `Agents.md`; mind the case on Windows).

## Known inconsistencies to flag, not silently resolve

- `AGENTS.md` §2 lists sources under `fuentes/` (`download.pdf` for Leite scenarios, `EBNF LEL (2).pdf`, the tagged interview `.docx`, the distillation PDF, the tags `.xlsx`, `LEL_..._Kernel_v2.docx`). None of these are in the repo. Per `AGENTS.md`, report missing methodological sources before claiming format conformance — in particular, don't write Leite scenarios from memory without `download.pdf`.
- The docs name **LEL kernel v2** (100 symbols: 20 S / 41 O / 20 V / 19 E; 373 impacts) as the baseline, but the repo contains `LEL_..._v3.1.pdf`. Confirm with the team which version is current before using those counts as a conservation check.

## Non-negotiable modeling rules (summary — full detail in `AGENTS.md`)

- Model the **macrosystem**, but never attribute to the core work done by external parties (extraction centers, transportista, FedEx, Ministerio, Korea lab, external bioinformatics pipeline, external APIs).
- Label every requirement claim as Firme / Deseable / Pendiente / Fuera de alcance / Aclaración del proyecto, with traceability to file/section and interview segment.
- LEL impacts are **kernel sentences** (executing subject + concrete present-tense verb + object); split compound actions without dropping activity.
- **Exceptions are separate scenarios**, linked traceably to their base scenario (D-04).
- Keep the four Korea states distinct (D-02) and the five pathologies exactly as in D-01.
- Never invent roles, thresholds, costs, events or policies; open items stay visibly pending.
