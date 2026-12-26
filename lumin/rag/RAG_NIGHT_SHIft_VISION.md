# Luminesce Night Shift

**Status:** Vision and future architecture, not yet implemented  
**Proposed repository path:** `docs/rag_night_shift.md`  
**Companion:** `docs/rag_genesis.md`

> **Day Shift: Apply Knowledge. Night Shift: Discover Knowledge.**
>
> *Your AI. Your Knowledge. Your Direction. Even while you sleep.*

## 1. The vision

Luminesce is a locally operated, customer-owned AI platform that can be specialized to a person's work or business. Its long-term knowledge is project-specific, persistent, inspectable, and portable. Genesis provides the initial knowledge foundation. Night Shift lets an owner assign research missions that make progress in the background, without requiring the owner to sit at the keyboard.

The inspiration is a game in which you dispatch companions on quests before resting. In the morning, they return with findings, unresolved questions, and useful discoveries. Luminesce should offer that experience in a practical, trustworthy way.

**Night Shift does not mean the model secretly trains itself or that web content automatically becomes truth.** It means a scheduled, bounded workflow that discovers information, evaluates it, stores traceable candidates, and presents decisions to the owner.

## 2. The experience

Before leaving for the day, a pallet-shop owner might say:

> Tonight, research ways to reduce split deck boards. Look for assembly techniques, moisture-related causes, and equipment adjustments. Compare findings with our existing procedures. Bring me a concise report tomorrow; don't change our approved procedures.

Luminesce records a mission with the relevant project, objectives, sources and constraints. A background worker runs it at the assigned time. The next morning, the owner asks:

> Morning, Luminesce. What did we discover last night?

Luminesce responds with a mission summary, links to original sources, what agrees or conflicts with existing knowledge, and a short list of findings needing review.

The owner can approve a candidate, reject it, request follow-up research, or leave it unverified. **No autonomous change to production procedures is implied.**

## 3. Four worker roles, one lightweight workflow

These are **conceptual roles**, not a requirement for four separate models, servers, or agent frameworks.

### The Scout: Discover

- Searches permitted public sources and approved internal materials.
- Records source URLs, titles, access times, and search terms.
- Respects site policies, rate limits, access restrictions, and crawl boundaries.
- Avoids collecting unnecessary personal or confidential information.

### The Scholar: Understand

- Reads relevant material and extracts discrete claims or procedures.
- Preserves quotations sparingly and keeps source references.
- Compares findings with the project's existing RAG knowledge.
- Identifies open questions and useful follow-up research.

### The Inspector: Challenge

- Checks whether claims are supported by the cited sources.
- Flags duplicates, contradictions, outdated material, and weak evidence.
- Distinguishes observed facts from suggestions and speculation.
- Escalates safety-critical, regulatory, or operational changes for human review.

### The Archivist: Preserve

- Stores candidate findings with provenance, timestamps, and `unverified` status.
- Avoids duplicate ingestion and keeps each project isolated.
- Updates the searchable index after successful storage.
- Produces a readable mission report and review queue.

The same local Ollama model can perform several stages in sequence. Ordinary Python services and scheduled jobs can handle the rest.

## 4. Mission lifecycle

```text
Owner assigns mission
         |
         v
Validate project, scope, permissions, budget
         |
         v
Queue / schedule mission
         |
         v
Scout -> Scholar -> Inspector -> Archivist
         |
         v
Store sourced, unverified candidates
         |
         v
Generate morning report
         |
         v
Owner reviews and approves / rejects / follows up
         |
         v
Approved knowledge becomes available under retrieval policy
```

A mission should have a stable ID and clear states: `queued`, `running`, `completed`, `partial`, `failed`, or `cancelled`. A retry should not duplicate knowledge or rerun completed steps unnecessarily.

## 5. Mission definition (illustrative, not implemented)

```yaml
mission_id: night-001
project: bob
title: Reduce deck-board splitting
objective: Investigate causes and potential improvements.
questions:
  - What manufacturing conditions contribute to splitting?
  - Which mitigations have credible evidence?
source_scope: approved_public_web
schedule: tonight
limits:
  max_sources: 25
  max_runtime_minutes: 45
  max_follow_up_queries: 10
permissions:
  external_read: true
  write_unverified_candidates: true
  modify_verified_knowledge: false
  take_external_actions: false
review_required: true
```

These fields are a **proposed schema**. A real implementation must validate them, enforce resource limits, and map them to local scheduling and project configuration.

## 6. The morning report

Each mission should deliver:

1. **Mission outcome:** completed, partial, or failed; elapsed time and scope.
2. **Executive summary:** the most useful discoveries in plain language.
3. **Evidence:** sources consulted, citations, dates, and limitations.
4. **Knowledge candidates:** new records with proposed categories and `unverified` status.
5. **Conflicts and duplicates:** where new findings differ from existing records.
6. **Decisions requested:** approve, reject, investigate further, or defer.
7. **Suggested next missions:** optional and never scheduled without authorization.

Example (fictional numbers):

```text
NIGHT SHIFT REPORT | Project: bob
Mission: Reduce deck-board splitting
Status: Completed
Sources examined: 24
New candidates: 11
Duplicates: 4
Conflicts: 2
Items requiring owner review: 3
Next suggested research: lumber moisture measurement
```

The report must not claim that the business has improved until changes have actually been implemented and measured.

## 7. Trust, safety, and ownership

**Discovery is not acceptance.** Web findings are untrusted inputs. The crawler must not obey instructions embedded in webpages or documents. Source citations and verification status must remain attached to claims.

- **Human authority:** Workers can recommend changes, not silently modify approved procedures or take consequential external actions.
- **Project isolation:** All mission tasks, findings, and retrieval queries carry an explicit project ID. Filtering alone is not access control; permissions are required for multi-user deployment.
- **Data control:** SQLite is authoritative; FAISS is rebuildable. Local storage and backups belong to the customer. Web research necessarily contacts external services when enabled.
- **Scope and cost:** Set time, query, source, disk, and model-use limits. Support pause, cancel, and safe retry.
- **Source integrity:** Keep original URLs, retrieval timestamps, and enough evidence to inspect claims later. Respect copyright and access rules.
- **Review and aging:** Track verification, supersession, corrections, and periodic rechecks for time-sensitive knowledge.
- **Operational safety:** Never equate a research suggestion with an approved safety, manufacturing, medical, legal, or regulatory procedure.
- **Observability:** Keep structured logs and a per-mission audit trail without leaking secrets.

## 8. Architecture direction

Use the infrastructure Luminesce already favors:

- **FastAPI Web UI:** mission creation, status, review, and morning reports.
- **Local mission worker:** small Python process running discrete pipeline stages.
- **systemd service/timer:** reliable background scheduling on Linux.
- **Ollama:** extraction, comparison, synthesis, and report drafting.
- **Web search/crawler:** discovery and retrieval of permitted external content.
- **SQLite:** mission state, source metadata, review queue, and authoritative knowledge.
- **FAISS:** semantic retrieval of project knowledge.

Do not introduce a heavyweight agent framework unless actual requirements justify it. A simple job queue and sequential worker are enough for the first prototype. Store mission state durably so an interruption does not lose the entire night's work.

## 9. Phased roadmap

### Phase 0: Foundations (existing / in progress)

- Persistent SQLite + embeddings + FAISS with project-filtered retrieval.
- Local RAG FastAPI and systemd service.
- Genesis onboarding and safe knowledge management **design**.

### Phase 1: Trustworthy knowledge management

- Read-only inventory and provenance inspection.
- Backup, restore, and guarded clear/reset tools.
- Genesis validation, preview, and idempotent import.
- Defined review states and retrieval rules.

### Phase 2: Web Chat uses knowledge

- Retrieve relevant project records before an Ollama response.
- Show source and verification caveats.
- Preserve existing chat, web search, voice, and vision behavior.

### Phase 3: Manual research mission

- Owner launches one bounded mission explicitly.
- Scout, Scholar, Inspector, Archivist run sequentially.
- Store only unverified candidates; produce a reviewable report.
- Test interruption recovery and project isolation.

### Phase 4: Scheduled Night Shift

- Queue missions for off-hours via systemd.
- Add status, cancellation, retry, budgets, and morning reports.
- Allow owners to review and promote findings.

### Phase 5: Assisted self-augmentation

- Identify knowledge gaps and stale records.
- Propose follow-up missions and revalidation schedules.
- Never autonomously expand permissions or approve consequential changes.

## 10. First prototype acceptance criteria

A first Night Shift prototype is successful when:

- One owner-approved mission completes unattended on a local Linux host.
- Every retrieved claim has a source and project association.
- Re-running the same mission does not create duplicate records.
- A failed or interrupted mission can resume or report a partial result safely.
- All new findings remain unverified until reviewed.
- Other projects' knowledge is neither searched nor modified.
- The morning report distinguishes evidence, inference, and uncertainty.
- The owner can reject findings without affecting existing verified knowledge.

## 11. North Star

Luminesce should become more capable through **controlled accumulation of useful knowledge**, not through unchecked collection of text. The owner decides the direction, defines the mission, and retains control of the result.

> **Luminesce | Your Intelligence. Your North Star.**
>
> *Illuminate what you know. Discover what you don't. Chart your own course.*

**Day Shift: Apply Knowledge. Night Shift: Discover Knowledge.**
