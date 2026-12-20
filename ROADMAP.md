# Luminesce Web UI Development Roadmap

**Goal:** Build a practical, modular, local-first multimodal AI assistant using the existing FastAPI Web UI, Ollama, Vosk, Melo/VITS ONNX, and semantic-memory foundation.

**Priority:** Finish documentation baseline, then Web Search first, followed by local RAG. The legacy TUI remains reference material, not the target architecture.

## Phase 0: Documentation and Baseline
**Status: Nearly complete**

- Finish documentation cleanup.
- Preserve legacy TUI/MCP code for reference.
- Document tested M60 installation.
- Verify dependencies and configuration.
- Commit a stable baseline.

**Deliverable:** Reproducible Luminesce Web UI installation.

## Phase 1: Web Search
**Priority: FIRST**

1. Review existing DuckDuckGo integration.
2. Add reliable search retrieval to the FastAPI backend.
3. Extract useful text from search results.
4. Augment the user's prompt with retrieved context.
5. Display source links in the Web UI.
6. Handle search failures gracefully.

**Design decision:** Web search should be optional and controlled by the user. No elaborate agent or tool registry required.

**Success test:** Ask Luminesce about something current, verify that it retrieves relevant information, and confirm the answer includes sources.

## Phase 2: Local RAG Integration
**Priority: SECOND**

1. Review the existing Python RAG implementation.
2. Verify embeddings and FAISS indexing.
3. Connect the Web UI to the RAG service.
4. Retrieve relevant document passages.
5. Inject passages into the Ollama prompt.
6. Display document references.

**Success test:** Ask questions about an ingested document and receive answers grounded in its contents.

## Phase 3: Unified Context Augmentation

Let Luminesce combine relevant context from:
- Web search
- Local RAG
- Semantic memory
- Uploaded documents
- User conversation

Build a lightweight context builder; keep each source independently configurable.

**Success test:** Combine relevant context without losing the original user question.

## Phase 4: Vision and Design Intelligence

- Analyze uploaded images.
- Extract colors and visual characteristics.
- Identify patterns and materials.
- Suggest complementary fabrics.
- Recommend thread, zippers, and hardware.
- Connect image analysis with product information.

**Example:** A quilting customer uploads a fabric photograph. Luminesce analyzes its colors and suggests coordinating materials using relevant product information.

**Success test:** Produce a useful material recommendation based on an uploaded image.

## Phase 5: Speech and Multimodal Refinement

- Refine browser microphone handling.
- Improve Vosk speech recognition.
- Improve Melo/VITS playback.
- Support speech interaction alongside text and images.
- Preserve the existing working voice components.

**Success test:** Speak a question, receive an answer, and hear Luminesce respond.

## Phase 6: Selective Tool Migration

Revisit useful capabilities from the TUI experiment:
- Weather
- Wikipedia
- Local utility functions
- Webpage reading
- MCP integration where genuinely beneficial

**Design decision:** MCP remains optional. Migrate useful capabilities, not the entire legacy architecture.

## Phase 7: Product Intelligence and Crawling

Once Web Search and RAG work together:
- Collect permitted product information.
- Build a searchable local product knowledge base.
- Refresh information periodically.
- Respect website access policies and rate limits.
- Connect retrieved products to Luminesce's design recommendations.

**Goal:** Support sewing, quilting, and later other small-business applications.

## Development Rules

1. One feature at a time.
2. Preserve existing working functionality.
3. Make small, testable changes.
4. Verify behavior before committing.
5. Document what actually works.
6. Keep the architecture simple.

## Immediate Next Step

Finish Phase 0 documentation and commit the stable baseline. Then inspect the existing Web Search implementation in `lumin/ui/web/` before making changes. Do not assume it needs to be rewritten.

---

*The old Ford stays in the garage. We can borrow its tools when needed.*
