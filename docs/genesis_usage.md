# Genesis Usage

**Status:** Tested prototype, December 27, 2026. **Runtime:** Luminesce on Pop!_OS with local RAG API.

## Purpose
Genesis bootstraps project-specific knowledge. It does not retrain Ollama or automatically verify imported claims. The example `genesis/bob.json` is fictional.

## Package

```json
{
  "project": "bob",
  "assistant_name": "Bob",
  "business_name": "Example Pallet Workshop",
  "industry": "pallet_manufacturing",
  "purpose": "Assist workers with pallet production and materials.",
  "knowledge": [
    {"content": "This example business manufactures wooden shipping pallets.", "source_type": "genesis", "source": "fictional-demo"},
    {"content": "Workers use lumber and mechanical fasteners to assemble pallets.", "source_type": "genesis", "source": "fictional-demo"},
    {"content": "Product specifications should be checked before selecting pallet materials.", "source_type": "genesis", "source": "fictional-demo"}
  ]
}
```

## Run

On the Linux runtime, from `~/Luminesce` with its venv activated:

```bash
python3 -m json.tool genesis/bob.json
python3 scripts/genesis.py genesis/bob.json
```

Preview must end with `Validation: PASS` and `Preview only. No knowledge was imported.`

To import, confirm the project identifier when prompted:

```bash
python3 scripts/genesis.py genesis/bob.json --import
# Type: bob
```

The importer sends each record to `POST http://127.0.0.1:8001/knowledge`. The service must be running locally. Import can partially succeed if a later request fails; check the records afterward.

## Verify

```bash
python3 scripts/rag_admin.py list --project bob
curl -s -X POST http://127.0.0.1:8001/search \
  -H 'Content-Type: application/json' \
  -d '{"project":"bob","query":"What materials are used to assemble pallets?"}'
```

In the December 27 test, Bob had 3 previous records, 3 Genesis records, and 6 total after import. The materials/fasteners Genesis record ranked first for the sample query. A second import returned the same three record IDs and the count stayed at 6.

## Current limitations

- The `assistant_name`, `industry`, and `purpose` metadata is previewed but not yet a persistent project configuration or chat persona.
- Validation currently checks required field presence and that `knowledge` is a list; it is not a complete schema/type/security validator.
- Import requires manual confirmation and local API access; it has no transaction spanning all records.
- New records are `unverified`. Do not import real business assertions from this fictional example.
- Web Chat does not yet retrieve RAG knowledge automatically.

**Next:** improve validation, add explicit project configuration and read-only Web Chat retrieval.
