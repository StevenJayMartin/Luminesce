# Genesis Usage

**Status:** CLI tested; Web API partially implemented and tested.

**Last verified:** December 31, 2026

**Runtime:** Luminesce on Pop!_OS with local RAG API.

## Purpose

Genesis bootstraps project-specific knowledge for Luminesce.

It allows an installation to initialize business-specific knowledge
without modifying the Luminesce core.

Genesis does not:
- Retrain Ollama models.
- Automatically verify imported claims.
- Automatically configure a Web Chat persona.
- Automatically make Web Chat knowledge-aware.

The example `genesis/bob.json` represents a fictional pallet workshop.

All demonstration knowledge must be treated as unverified.

## Genesis Package

Example: `genesis/bob.json`

```json
{
  "project": "bob",
  "assistant_name": "Bob",
  "business_name": "Example Pallet Workshop",
  "industry": "pallet_manufacturing",
  "purpose": "Assist workers with pallet production and materials.",
  "knowledge": [
    {
      "content": "This example business manufactures wooden shipping pallets.",
      "source_type": "genesis",
      "source": "fictional-demo"
    },
    {
      "content": "Workers use lumber and mechanical fasteners to assemble pallets.",
      "source_type": "genesis",
      "source": "fictional-demo"
    },
    {
      "content": "Product specifications should be checked before selecting pallet materials.",
      "source_type": "genesis",
      "source": "fictional-demo"
    }
  ]
}
```

## Genesis CLI

From the Luminesce repository on Linux:

```bash
cd ~/Luminesce
source venv/bin/activate
```

Validate JSON:

```bash
python3 -m json.tool genesis/bob.json
```

Preview Genesis:

```bash
python3 scripts/genesis.py genesis/bob.json
```

Expected messages:

```text
Validation: PASS
Preview only. No knowledge was imported.
```

### Import Knowledge

Ensure the RAG service is running:

```bash
systemctl status lumin-rag.service
```

Import:

```bash
python3 scripts/genesis.py genesis/bob.json --import
```

When prompted, type:

```text
bob
```

Genesis sends each knowledge record to:

```text
POST http://127.0.0.1:8001/knowledge
```

The RAG API generates embeddings and persists knowledge in SQLite.

FAISS is rebuilt after ingestion.

### Import Safety

The database implementation provides:

- Project-scoped duplicate detection.
- SQLite transactions for individual records.
- Atomic storage of knowledge and embeddings.
- Serialized competing database writers.
- Validation of 768-dimensional embeddings.
- Default `unverified` knowledge status.
- Protection against writing to an unmounted knowledge SSD.

The complete Genesis import is not a single transaction.

If an import fails partway through, previously imported records
may remain stored.

A FAISS rebuild failure may also require index recovery.

## Verify Imported Knowledge

List records:

```bash
python3 scripts/rag_admin.py list --project bob
```

Test retrieval:

```bash
curl -s -X POST http://127.0.0.1:8001/search \
  -H "Content-Type: application/json" \
  -d '{"project":"bob","query":"What materials are used to assemble pallets?"}'
```

### December 27, 2026 Test Results

- Bob initially contained 3 records.
- Genesis imported 3 additional records.
- Total after import: 6 records.
- The materials/fasteners record ranked first for the sample query.
- Reimporting returned the same three record IDs.
- The record count remained at 6.

Duplicate prevention was successfully demonstrated.

---

# Genesis Web API

**Status:** Partially implemented and tested December 31, 2026.

Genesis Web integration uses:

```text
lumin/ui/web/routes/genesis.py
```

The router is registered in:

```text
lumin/ui/web/app.py
```

The implementation uses FastAPI's existing router architecture.

No changes to the Genesis CLI were required.

## Available Endpoints

| Method | Endpoint | Status |
|--------|----------|--------|
| GET | /api/genesis/projects | Tested |
| GET | /api/genesis/preview/{project} | Tested |
| POST | /api/genesis/import | Authentication tested; importing disabled |

The Web UI service runs on port 8000.

### List Genesis Projects

```bash
curl -s http://127.0.0.1:8000/api/genesis/projects
```

Verified response:

```json
{
  "projects": ["bob"]
}
```

### Preview Genesis Configuration

```bash
curl -s http://127.0.0.1:8000/api/genesis/preview/bob \
  | python3 -m json.tool
```

Verified response includes:

- Project identifier.
- Assistant name.
- Business name.
- Industry.
- Purpose.
- Knowledge record count.
- Knowledge records and source metadata.

December 31 test:

```text
Project: bob
Assistant: Bob
Business: Example Pallet Workshop
Knowledge records: 3
Validation: PASS
```

The Web API returns structured JSON rather than CLI output.

Preview does not modify the knowledge database.

---

# Genesis Administrator Security

**Status:** Implemented and tested December 31, 2026.

Genesis imports are protected using a lightweight
administrator API key.

The implementation uses:

```python
secrets.compare_digest()
```

The administrator key is generated using cryptographically
secure random bytes.

It is not Base64 encoded.

The setup generates 32 random bytes represented as
64 hexadecimal characters.

## Security Architecture

Luminesce is a local-first application.

Current deployment requirements:

- No public Internet exposure.
- No DMZ-to-Luminesce inbound bridge.
- No public port forwarding.
- No publicly accessible reverse proxy.
- RAG API bound to 127.0.0.1.
- Web UI accessible only through approved private-network paths.
- Administrative operations require authorization.
- Controlled outbound research may be permitted.

The Web UI currently uses HTTP.

Administrator credentials must not be transmitted over
untrusted networks.

Until transport security is implemented, authenticated
administrative requests should originate locally through
127.0.0.1.

LAN-only deployment does not replace authentication,
firewall rules, or appropriate host security.

## Administrator Key Configuration

### 1. Create Protected Directory

```bash
sudo install -d -m 700 /etc/luminesce
```

### 2. Generate Administrator Key

```bash
sudo bash -c 'umask 077; printf "LUMIN_GENESIS_ADMIN_KEY=%s\n" "$(openssl rand -hex 32)" > /etc/luminesce/web-admin.env'
```

The administrator key must never be committed to Git.

### 3. Verify Permissions

```bash
sudo stat -c '%a %U:%G %n' /etc/luminesce/web-admin.env
```

Expected:

```text
600 root:root /etc/luminesce/web-admin.env
```

### 4. Configure systemd

Edit the Web UI service override:

```bash
sudo systemctl edit lumin-web.service
```

Add:

```ini
[Service]
EnvironmentFile=/etc/luminesce/web-admin.env
```

### 5. Activate Configuration

```bash
sudo systemctl daemon-reload
sudo systemctl restart lumin-web.service
```

Verify:

```bash
systemctl status lumin-web.service --no-pager
```

The December 31 test confirmed the Web UI started
successfully with the systemd override.

## Authentication Tests

### Missing Administrator Configuration

When the environment variable is not configured:

```text
HTTP 503 Service Unavailable
```

Response:

```json
{
  "detail": "Genesis administration is not configured"
}
```

**Result: PASS**

### Missing Administrator Credentials

When the administrator key is configured but not supplied:

```text
HTTP 403 Forbidden
```

Response:

```json
{
  "detail": "Genesis administrator authorization required"
}
```

**Result: PASS**

### Valid Administrator Credentials

A request containing the correct administrator key was accepted.

Verified response:

```json
{
  "success": false,
  "project": "bob",
  "message": "Confirmation accepted. Import not yet enabled."
}
```

**Result: PASS**

This confirms authentication and project confirmation work.

It does not mean knowledge was imported.

The import operation remains deliberately disabled.

## Security Notes

- Store administrator secrets outside the repository.
- Never print administrator keys in logs.
- Never include real secrets in documentation.
- Never commit environment files containing credentials.
- Do not expose the current Web UI to the public Internet.
- API-key authentication is not a replacement for HTTPS.
- Browser-based administration requires additional security review.

---

# Current Limitations

1. Web-based Genesis imports remain disabled.
2. No graphical Genesis onboarding form exists yet.
3. Genesis metadata does not automatically configure chat identity.
4. Web Chat does not yet retrieve project RAG knowledge.
5. Genesis validation is not a complete schema/security validator.
6. Import operations are not atomic across all records.
7. Administrator authentication is currently API-key based.
8. A full browser administration security model is not implemented.

# Planned Development

## Phase 1: Complete Genesis Web Import

- Reuse the existing RAG ingestion API.
- Require administrator authorization.
- Require explicit project confirmation.
- Validate the Genesis package.
- Preserve source metadata.
- Preserve unverified status.
- Return a structured import report.
- Test duplicate imports and partial failures.

## Phase 2: Genesis Browser Onboarding

Provide a simple interface to:

1. Create a project.
2. Name the assistant.
3. Describe the business.
4. Enter foundational knowledge.
5. Preview configuration.
6. Confirm initialization.
7. Begin chatting.

## Phase 3: Knowledge-Aware Web Chat

Connect Web Chat to project-scoped RAG retrieval.

Initial target:

```text
User:
Bob, what materials do we use to assemble pallets?
```

Expected behavior:

- Identify project `bob`.
- Retrieve relevant Genesis knowledge.
- Include retrieved context in the Ollama request.
- Explain that demonstration knowledge is unverified.
- Preserve normal chat functionality when RAG is unavailable.

---

# Development Principle

Genesis establishes knowledge.

RAG preserves and retrieves knowledge.

Day Shift applies knowledge.

Night Shift discovers knowledge.

Development follows:

**Inspect → Implement → Test → Document → Commit**