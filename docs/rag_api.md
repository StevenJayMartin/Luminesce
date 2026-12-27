# Luminesce RAG API

**Status:** Tested on Pop!_OS host `192.168.1.196`, local bind `127.0.0.1:8001`. The API is not an authenticated multi-tenant boundary.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Check service health |
| POST | `/knowledge` | Store project knowledge and embedding |
| POST | `/search` | Retrieve relevant project records |

`/search` uses **POST**, not GET; a GET request returned HTTP 405 in testing.

### Health

```bash
curl -s http://127.0.0.1:8001/health
```

Observed:

```json
{"status":"ok","service":"luminesce-rag"}
```

### Ingest knowledge

```bash
curl -s -X POST http://127.0.0.1:8001/knowledge \
  -H 'Content-Type: application/json' \
  -d '{"project":"bob","content":"Pallet deck boards must be securely fastened.","source_type":"worker","source":"api-test"}'
```

Observed response shape:

```json
{"status":"stored","id":"26108433-ac89-4560-b8d5-f3bd8408d1a0","project":"bob"}
```

Repeating the same content for the same project returned the same ID in testing. Existing historical duplicates are not automatically removed.

### Search

```bash
curl -s -X POST http://127.0.0.1:8001/search \
  -H 'Content-Type: application/json' \
  -d '{"project":"bob","query":"What materials are used to assemble pallets?"}'
```

The response has `project` and `results`. Each result includes `id`, `project`, `content`, `source_type`, `source`, `status`, timestamps, and `distance`. Lower L2 distance indicates a closer vector match; it is **not** a probability or reliability score. The Genesis materials/fasteners record ranked first in the December 27 test.

## Operational behavior

- SQLite stores knowledge and embeddings; FAISS is rebuilt from SQLite on service startup.
- New ingestion updates the index and makes records searchable without a restart in the tested path.
- Project filtering limits returned results, but does not authenticate users.
- Source and `unverified` status should be shown to users when knowledge is used in chat.
- The local-only bind is intentional; do not expose this API directly to untrusted networks without authentication and authorization.

## Errors and limits

- Missing/invalid fields may return validation errors; exact response details should be confirmed against the current server code.
- The service depends on its knowledge mount and local Ollama embedding model.
- The API does not currently provide documented list, edit, verify, delete, reset, or restore endpoints.
