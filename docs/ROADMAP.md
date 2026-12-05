# SAP Basis Sentinel: roadmap and progress

Last updated: 5 December 2026. Update the status column when an item lands and add a line to the decision log when scope changes.

## Product direction

| | Decision |
|---|---|
| Business model | Licensed, self-hosted product. Each customer runs their own installation (single tenant per install). |
| Target estates | S/4HANA on HANA, ECC on Oracle/Db2/MSSQL/ASE, SAP Java (PI/PO, Portal). RISE/hyperscaler-managed estates are out of scope for now. |
| Next milestone | Live sales demo for customer Basis leads and managers, run from a laptop on the simulator. |
| Target date | Demo-ready by **Friday 18 December 2026**. |
| After the demo | Per-host metrics for systems with several application servers, then SQL monitoring for non-HANA databases. |

Status values: **Done**, **In review** (PR open), **In progress**, **Next**, **Planned**, **Candidate** (not yet prioritised).

## Phase 0: land in-flight work (week of 7 December)

| # | Item | Status | Notes |
|---|---|---|---|
| 0.1 | Per-system monitoring layer selection | In review | PR #20. Collectors, RFC, ABAP agent and daily checks honour the selected layers. |
| 0.2 | Environment switcher (DEV/QAS/PRD scope for fleet pages) | In review | PR #21, stacked on #20. View-only by decision (see log). |
| 0.3 | README: scheduler HA statement | Done | README said "keep exactly one scheduler replica"; the PostgreSQL leader lock (PR #14) already allows a standby replica. |

Exit: #20 and #21 merged to `main`. Demo work branches from `main`.

## Phase 1: demo readiness (7–18 December 2026)

The demo audience is technical (Basis leads), so every story must hold up to "show me the detail". Four stories must work on cue:

1. **Discover from one OS login**: host and `<sid>adm` in, application/database/OS layers found, monitoring running.
2. **Incident → RCA → resolve**: a fault appears, an incident opens, RCA ranks the right cause, the operator acknowledges, comments and resolves.
3. **Mixed-estate landscape view**: S/4HANA on HANA, ECC on Oracle and PI/PO side by side, with DEV → QAS → PRD transport routes.
4. **Daily checks and executive report**: the morning Basis checklist across the fleet, printed or saved as PDF.

| # | Item | Status | Est. | Acceptance |
|---|---|---|---|---|
| D1 | **Demo fleet seed and reset** (`backend/scripts/demo_seed.py`) | Next | 1.5 d | One command takes an empty database to the full demo fleet in under 2 minutes. Systems are registered through the real discovery path (`simulator-<sid>`), not inserted directly. Fleet: Finance S/4HANA (S4D, S4Q, S4P), Legacy ERP ECC on Oracle (ECD, ECQ, ECP), Integration PI/PO (PID, PIP), BW/4HANA (BWP); transport routes; admin/operator/viewer users; one scheduled maintenance window. `--reset` wipes and re-seeds. |
| D2 | **Seven days of history** | Next | 1.5 d | Charts, availability %, anomaly baselines (at least 12 h) and capacity forecasts are populated right after seeding. Includes two or three resolved past incidents with timelines and comments. |
| D3 | **Demo scenario panel** (simulator-only, admin-only) | Next | 2 d | Scenarios: HANA memory pressure on S4P; Oracle process down on ECP; qRFC/IDoc backlog on PIP; dialog work-process exhaustion plus long-running SM12 locks on ECP; clear all. Triggering a scenario runs the affected collectors at once. The incident opens within one cycle and RCA ranks the injected cause first. The API returns 404 unless `SIMULATOR_ENABLED=true`, which production configuration validation already refuses. Tests cover both. |
| D4 | **Printable daily-checks report** | Next | 1.5 d | Report page scoped by the selected environment: fleet summary, pass/warning/critical grid per system, top findings with the SAP transaction to open, and sign-off status (reviewer, time). Print CSS for A4 with no navigation and page breaks per landscape. Browser "Save as PDF" gives a clean 2–4 pages for the demo fleet. Built on the existing daily-checks and reviews APIs. |
| D5 | **Demo-path QA and polish** | Planned | 2 d | A Playwright script walks all four stories in light and dark themes. Fix rough edges found: empty and loading states, slow pages, wording. Discovery of one system finishes in under 30 s. |
| D6 | **Demo runbook** (`docs/demo-script.md`) | Planned | 0.5 d | Talk track per story, setup and reset steps, the answer to "has this run on a real SAP system?", and a fallback if a step fails live. |

Order: D1 → D2 → D3 → D4 → D5 → D6. About 9 working days against 10 available, so D5 and D6 absorb any slip. Cut order if needed: D6 first, then fewer D3 scenarios (keep HANA memory and Oracle down).

## Phase 2: monitoring depth for mixed estates (January–February 2027)

| # | Item | Status | Notes |
|---|---|---|---|
| 2.1 | **Host dimension for telemetry** | Planned | Today `host.*` metrics have no host, so systems with several application servers report only the PAS host, and the database host uses separate `db.host_*` names. Add a host to metric points, one OS collector per host (SSH or node_exporter), per-host rules and charts in the Infrastructure tab, and keep the old metric names readable for existing history. This also unblocks cross-system RCA. |
| 2.2 | **Oracle SQL collector** | Planned | Read-only monitoring user. Tablespace fill and autoextend headroom, archive log/FRA usage, last RMAN backup, blocking sessions, long-running SQL counts. `python-oracledb` thin mode needs no Instant Client, which suits air-gapped installs. Simulator support and daily-check mapping (DB02, DB12). |
| 2.3 | **MSSQL, Db2 and ASE SQL collectors** | Planned | Same interface as 2.2. Proposed order MSSQL → Db2 → ASE; reorder based on pilot customers' databases. Driver packaging (ODBC, `ibm_db`) must work offline. |
| 2.4 | **Live-system validation** | Planned | Run every collector against at least one real S/4HANA, one ECC on Oracle and one PI/PO system, and record the results in `docs/collector-audit.md`. Collectors are currently verified against stand-ins only; this must happen before the first paid installation. |

## Phase 3: general availability of the licensed product (target Q1 2027)

| # | Item | Status | Notes |
|---|---|---|---|
| 3.1 | Licence keys | Planned | Signed offline licence file (customer, expiry, licensed system count), grace period, no phone-home so air-gapped sites work. |
| 3.2 | Offline installer and upgrades | Planned | Versioned images, an offline bundle (`docker save`, optional HANA client), upgrade and rollback on top of `docs/production-readiness.md`. |
| 3.3 | Support bundle | Planned | One-click diagnostics export: versions, redacted configuration, scheduler health, collector errors. |
| 3.4 | Java / PI-PO depth | Planned | PI message monitoring (error and backlog counts), adapter/channel status, Java server nodes. Today Java systems get availability and processes only. |
| 3.5 | Single sign-on (OIDC/SAML) | Candidate | Enterprise customers usually expect Entra ID or Okta login. Likely required for GA; confirm with pilot customers. |

## Backlog candidates (not prioritised)

- ITSM integration: create and update ServiceNow/Jira tickets from incidents.
- Cross-system RCA using the dependency topology (needs 2.1).
- SAP security baseline content pack on the configuration-drift engine.
- System refresh (post-copy) phase 1: pre/post snapshot diff and tracked checklist.
- Synthetic Fiori/SAP GUI transaction monitoring.
- Scheduled email digest and server-generated PDF reports (after D4).
- Per-environment access control and alert routing (declined 2026-11-23; revisit if a customer needs it).
- Integration monitoring across IDoc, RFC, PI/PO and Integration Suite.
- RISE / Cloud ALM data sources (out of current scope).

## Delivered

| Area | What shipped | PRs |
|---|---|---|
| Foundation | System registry with product profiles, certificate monitor, table growth, user/licence optimiser, transport pre/post checks, transport routes | #1 |
| Live monitoring | sapcontrol, HANA SQL, SSH and node_exporter collectors; availability, work processes, errors, interfaces, HANA health and backups | #1, #9, #10 |
| Discovery and control | Three-layer discovery from one OS login; start/stop/restart with reason, audit and maintenance window | #1, #13 |
| ABAP data | Live ABAP signals through sapstartsrv, RFC collector, ABAP push agent with least-privilege authorisation checks | #15, #16, #18 |
| Incidents and intelligence | Rules, incident lifecycle, maintenance windows, notifications; anomaly detection, capacity forecast, correlation, evidence-based RCA | #1, #7, #8 |
| Basis operations | Daily checks with sign-off and CSV export | #17 |
| Storage and scale | TimescaleDB-ready telemetry, 50 systems / 200 collectors, scheduler leader lock with standby | #5, #14 |
| UI | shadcn/ui + Tailwind console, system workspace, landscape diagrams, command palette | #3, #4, #11, #12 |
| Production hardening | Fail-fast production configuration, readiness endpoint, secure container defaults, ABAP lint for NW 7.50 and S/4HANA 7.58 | #18, #19 |

## Risks

| Risk | Mitigation |
|---|---|
| Collectors have only been verified against stand-ins, and a Basis audience will ask about real systems. | D6 prepares an honest answer; 2.4 validates on real systems before the first paid installation. |
| The demo depends on the simulator behaving predictably. | D3 injects faults on cue instead of relying on random noise; D1 resets to a known state in under 2 minutes. |
| Demo-only code reaching a customer installation. | Scenario API returns 404 unless `SIMULATOR_ENABLED`, which production validation refuses; tests enforce both. |
| Two weeks is tight. | Cut order defined in Phase 1. |

## Decision log

| Date | Decision |
|---|---|
| 2026-11-22 | Monitoring layers are selectable per system (application, database, OS). |
| 2026-11-23 | Environment switcher is view-only; per-environment access control and alert routing declined. |
| 2026-12-05 | Target model: licensed, self-hosted, single tenant per install. Next milestone: live simulator demo for Basis leads by 18 December. Demo faults through a simulator-only admin panel. Executive report as a printable page (browser PDF), not server-side PDF or email. After the demo: host dimension first, then non-HANA SQL collectors. Roadmap tracked in this file. |
