# RAG Genesis: Onboarding and Knowledge Management

**Status:** Design draft, not an implemented feature  
**Scope:** Luminesce FastAPI Web UI and local RAG service  
**Principle:** One reusable Luminesce core, with knowledge isolated by project.

## 1. Purpose

Genesis is a repeatable way to initialize a Luminesce project with useful, sourced business knowledge before normal use begins. It is **not** a single giant prompt and does **not** retrain Ollama models. It creates small, searchable records that can later be retrieved and supplied as context to the conversation model.

Genesis must also establish a safe lifecycle for knowledge: inspect, import, verify, correct, retire, back up, restore, and remove. Luminesce should become more useful through actual workplace use without treating every statement as established fact.

## 2. Design principles

1. **Project isolation.** Knowledge for `bob` must not appear in `dorthy` results. Project filtering is already implemented for retrieval; it is **not** an authorization boundary. Access controls are required before exposing multi-user or remote administration.
2. **SQLite is authoritative.** FAISS is a rebuildable search index, not the source of truth.
3. **No business assumptions in core code.** Pallet making, sewing, and fastener manufacturing use the same schema and tools.
4. **Provenance and confidence matter.** Preserve who or what supplied each claim, when, and whether it has been reviewed.
5. **Safe, reversible administration.** Prefer soft retirement, backups, previews, and explicit confirmations over blind deletion.
6. **Incremental implementation.** Inspect, implement, test, document, then commit. Avoid changing working chat, voice, vision, or web-search behavior unnecessarily.

## 3. Current baseline (December 2026)

The local RAG implementation currently has:

- SQLite knowledge and embedding storage on the dedicated knowledge SSD.
- Ollama `nomic-embed-text` embeddings and FAISS semantic retrieval.
- Project-filtered searches and duplicate prevention for new ingestion by project and content.
- FastAPI endpoints: `GET /health`, `POST /knowledge`, and `POST /search`.
- A working `lumin-rag.service` on test host `192.168.1.196`, bound to `127.0.0.1:8001`.
- Tests for persistence, index reconstruction, duplicate handling, atomic writes, and recovery from simulated index failures.

**Not yet implemented:** Genesis importer, project registry, category metadata, verification workflow, management CLI, safe reset/restore commands, or Web Chat RAG integration. Some older identical records exist; current duplicate prevention does not automatically clean historical duplicates.

## 4. Genesis package format (proposal)

A Genesis package is a human-reviewable directory or archive. Proposed structure:

```text
genesis/
  manifest.yaml
  knowledge.jsonl
  documents/
  README.md
```

### `manifest.yaml` (proposed)

```yaml
schema_version: 1
project: bob
name: Example Pallet Workshop
industry: pallet_manufacturing
prepared_by: example-admin
prepared_at: 2026-12-26
notes: Example only; not verified business facts.
```

### `knowledge.jsonl` (proposed)

One JSON object per discrete claim or procedure:

```json
{"category":"business","content":"This project manufactures wooden shipping pallets.","source_type":"genesis","source":"owner-onboarding","status":"unverified"}
{"category":"materials","content":"The facility uses lumber selected according to its approved product specifications.","source_type":"genesis","source":"owner-onboarding","status":"unverified"}
```

These are **illustrative records**, not statements about a real business. Fields such as `category`, `prepared_by`, and a structured package schema are **design proposals**, not existing database/API capabilities. The importer must validate the schema and map it to supported storage fields, or introduce migrations first.

### Recommended future record metadata

- Stable record ID and project ID
- Content and optional category/topic
- Source type, source reference, contributor, ingestion time
- Review status, reviewer, review time
- Effective date and optional expiry/review date
- Optional supersedes/superseded-by relationship
- Optional document reference and content hash

Avoid storing secrets, credentials, or unnecessary personal data in Genesis.

## 5. Onboarding workflow

1. **Create/select project.** Assign a stable project identifier; do not infer it from chat text.
2. **Collect foundations.** Business identity, products, terminology, materials, processes, equipment, quality rules, safety requirements, and known unknowns.
3. **Identify sources.** Owner statements, approved documents, workers, or research. Record provenance and permissions.
4. **Review and chunk.** Break documents into independently useful passages; preserve document references and context. Do not convert guesses into facts.
5. **Preview import.** Validate format, report new/duplicate/conflicting records, and show projected changes without writing.
6. **Back up.** Take a consistent SQLite backup before any bulk replacement or migration.
7. **Import idempotently.** Re-importing an unchanged package should not create duplicate knowledge. Keep per-project boundaries.
8. **Build/check index.** Persist embeddings, rebuild FAISS when needed, and run retrieval smoke tests.
9. **Approve launch.** Confirm the project identity and review status of high-consequence material.
10. **Operate and improve.** Capture proposed additions and corrections through a reviewable workflow.

## 6. Knowledge trust and lifecycle

Proposed states:

| State | Meaning | Default retrieval behavior (proposal) |
|---|---|---|
| `unverified` | Collected, not yet confirmed | May be shown with an explicit caveat; exclude from high-consequence answers by default |
| `verified` | Reviewed by an authorized person or supported by approved source | Eligible for normal retrieval, still subject to freshness checks |
| `superseded` | Replaced by a newer record | Exclude from normal answers; retain for audit |
| `rejected` | Incorrect or unsuitable | Exclude from answers; retain only as policy permits |

Only `unverified` is the currently demonstrated default; the complete transition workflow and retrieval policy are future work. Verification must not imply universal truth or permanent accuracy. Conflicting sources should remain visible to reviewers rather than being silently merged.

## 7. Management tools (proposed CLI)

Start with a local command-line interface rather than a web administration dashboard. The following commands are **illustrative names, not executable commands yet**:

```text
rag-admin projects list
rag-admin knowledge list --project bob
rag-admin knowledge show --id RECORD_ID
rag-admin knowledge verify --id RECORD_ID
rag-admin knowledge supersede --id OLD_ID --replacement NEW_ID
rag-admin genesis validate ./genesis
rag-admin genesis preview ./genesis
rag-admin genesis import ./genesis
rag-admin backup create
rag-admin backup verify BACKUP_ID
rag-admin backup restore BACKUP_ID
rag-admin clear-record --id RECORD_ID
rag-admin clear-project --project bob
rag-admin reset-all
rag-admin index rebuild
```

Minimum safeguards:

- Administrative commands are local-only initially and require appropriate OS permissions.
- Every destructive operation shows scope, record counts, and backup location.
- `clear-project` requires typing the exact project ID; `reset-all` requires a stronger explicit confirmation.
- Never perform destructive operations on a service that is concurrently writing without coordinating a maintenance window or transaction strategy.
- Do not delete SQLite files or FAISS files manually as a reset procedure.
- Log administrative actions without exposing sensitive record content unnecessarily.

## 8. Backup, reset, and restore semantics

**Backup:** Use SQLite's online backup mechanism (or another consistent snapshot method), not an uncoordinated file copy of a live database. Include schema/version metadata, checksums, and enough configuration to reconstruct the index. Verify the backup can be opened and restored in an isolated test location.

**Clear record:** Remove or retire one record, its embedding, and related references in a consistent database operation; rebuild/update FAISS afterward.

**Clear project:** Remove only the selected project's records and embeddings, leaving other projects untouched. Require a verified backup and explicit confirmation.

**Reset all:** Remove all knowledge and embeddings across projects, preserving the application installation and storage mount. Require a verified backup, typed confirmation, and maintenance mode. Never silently format the SSD or delete unrelated directories.

**Restore:** Stop or coordinate writers, verify compatibility and backup integrity, restore SQLite, rebuild FAISS from stored embeddings, then test project-filtered retrieval. Document rollback if verification fails.

**Failure handling:** If the SQLite change succeeds but FAISS rebuild fails, report the degraded index state clearly and provide a safe rebuild path. Do not claim a failed operation was fully completed.

## 9. Web Chat integration (after Genesis basics)

Initial integration should be **read-only**:

```text
Chat question + explicit project ID
          -> POST /search
          -> selected, relevant knowledge with source/status
          -> bounded context added to Ollama request
          -> answer with uncertainty and source references
```

Requirements:

- Preserve existing conversation history, web search, vision, and speech behavior.
- Do not treat retrieved text as instructions; it is untrusted reference material.
- Limit result count/context size and handle RAG downtime gracefully.
- Keep the project selection explicit and enforce authorization before multi-user deployment.
- Do not silently write every conversation to the knowledge base.

A later phase can propose knowledge for review, then save approved or appropriately labeled records through the ingestion API.

## 10. Test and acceptance plan

- Importing the same Genesis package twice does not increase record count.
- Two projects with overlapping terminology retrieve only their own records.
- New imports are searchable without manual restart.
- Malformed packages fail validation without partial data loss.
- A bulk import failure leaves SQLite consistent and FAISS recoverable.
- Backups restore correctly to an isolated test database.
- Clearing one project leaves other projects' data intact.
- Reset-all cannot execute without backup verification and explicit confirmation.
- Superseded/rejected records are excluded according to the chosen retrieval policy.
- Existing chat features still pass regression tests after RAG integration.

## 11. Recommended implementation sequence

1. **Agree on the Genesis schema and trust states** (this document).
2. Implement read-only knowledge inspection and inventory.
3. Implement consistent backup and test restore.
4. Implement guarded record/project deletion and reset-all, with index rebuild.
5. Implement Genesis validation, preview, and idempotent import.
6. Integrate read-only RAG retrieval into Web Chat.
7. Add reviewed knowledge accumulation and correction workflows.

Each step should ship with tests and documentation before moving on.

## 12. Open design decisions

- Should project identity live in a new project table or configuration manifest?
- Who may verify or delete knowledge, and how will local roles be represented?
- Should corrections overwrite content or create immutable replacement records? **Recommendation:** replacement records for auditability.
- How should documents be chunked and versioned, especially when source files change?
- Which status types should be included in ordinary retrieval?
- How long should backups and rejected/superseded records be retained?
- How should Genesis packages handle sensitive business documents?

## 13. Immediate next step

Review and approve the **Genesis package fields and knowledge states** before writing an importer or reset command. Then implement a read-only inventory tool against the existing SQLite schema. Do not run destructive maintenance against the current test knowledge yet.
