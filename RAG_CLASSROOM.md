# Luminesce RAG Classroom

**A seven-class introduction to retrieval, embeddings, persistent memory, and the Luminesce architecture**  
**Status:** Educational notes and proposed architecture, not a claim that every component is implemented.  
**Principle:** Luminesce should become more knowledgeable through actual use, while remaining lightweight and usable for many kinds of projects.

## Class 1: Is RAG another AI model?

**RAG (Retrieval-Augmented Generation) is primarily a method, not a second conversational LLM.** It retrieves external knowledge and supplies it to a main LLM as context for answering a question.

Think of the main LLM as the worker who interprets and answers, and RAG as the searchable reference library that brings relevant material to the worker.

- The **main LLM** generates an answer.
- The **RAG pipeline** finds related information outside the LLM's trained weights.
- A RAG system may use a separate **embedding model**, but that model is not another chat model.
- Typical RAG **does not retrain** the main LLM.

**Luminesce example:** A user asks which zipper to use on a heavy canvas tote. RAG can retrieve actual product specifications maintained in a knowledge base, allowing the main LLM to answer with specific evidence instead of only general training.

**Takeaway:** RAG is a helper that retrieves knowledge; it is not an LLM that independently learns alongside the main LLM.

---

## Class 2: What does RAG store?

A practical knowledge system retains three related things:

1. **Original text or document chunks:** human-readable passages from manuals, worker reports, procedures, and research.
2. **Embeddings:** numerical vectors generated from these chunks to enable similarity search.
3. **Metadata:** the source, project, dates, verification status, permissions, and pointers connecting the vectors to the original text.

For instance, a document chunk might say: "Machine 4 had a recurring thread defect associated with worn tooling." An embedding model creates its vector, and the RAG application keeps the connection between that vector and the readable record.

**Important distinction:** Plain FAISS principally indexes and searches vectors. It does **not** automatically preserve the original prose, source tracking, or approvals. Luminesce must manage those separately.

### Two different operations

**Ingest knowledge (persistent):** collect and clean text → split into chunks → embed → index the vectors → preserve text and metadata.

**Ask a question (usually temporary):** embed the incoming question → search the index → retrieve matched original passages → give them to the LLM. The question vector and eventual answer are **not automatically saved** to RAG.

Web-search results can be used immediately for one answer, or deliberately selected for permanent ingestion. Those are distinct choices.

**Takeaway:** Embedding does not mean storage. The application decides what becomes durable knowledge.

---

## Class 3: How can numbers represent meaning?

An **embedding** is a vector, or ordered list of numerical values, that represents features of text in a learned mathematical space.

Consider:

- "The steel bolt has damaged threads."
- "The fastener has stripped threads."
- "The supplier delivered blue fabric."

An embedding model aims to place the two fastener-related passages closer together than the unrelated fabric passage, even though they differ in wording.

**Fictional teaching vectors, NOT actual Nomic output:**

```python
bolt_damage = [0.81, 0.72, 0.15]
stripped_threads = [0.79, 0.74, 0.17]
blue_fabric = [0.12, 0.18, 0.91]
```

Do **not** read an individual coordinate as meaning "bolt," "steel," or "damage." Meaning is expressed by the relationships among entire vectors. The `nomic-embed-text:latest` model is our existing embedding baseline; the standard Nomic v1.5 output is 768-dimensional.

For Nomic embedding retrieval, its documentation distinguishes the `search_document:` prefix for material to index from `search_query:` for search questions. Verify the way our actual Ollama integration handles these when we inspect code.

**Takeaway:** Embeddings let Luminesce find related concepts rather than relying solely on exact keywords.

---

## Class 4: How does FAISS search?

**FAISS** is a library for efficient similarity search over vectors. It is not NumPy itself, although its Python interface uses NumPy arrays (commonly `float32`).

Suppose FAISS has indexed 10,000 knowledge chunks. A worker asks: "Why are stainless bolts developing spots?"

1. Nomic embeds the question.
2. FAISS compares its vector with indexed vectors, according to a similarity or distance measure.
3. FAISS returns vector identifiers and scores for the nearest matches.
4. Luminesce uses those identifiers to retrieve original text and source information.

**Top-K** means the number of nearest results requested. `k = 3` requests three nearby matches. Depending on the index, a lower *distance* or higher *similarity score* can indicate a better match. Do not compare scores without knowing the metric.

**Caution:** A close vector match is not proof of truth, applicability, or safety. Metadata, source quality, permissions, and human verification still matter.

**Takeaway:** Nomic makes vectors; NumPy manages numeric arrays; FAISS finds similar vectors; Luminesce connects those results back to readable knowledge.

---

## Class 5: What is prompt augmentation?

The **weights of an LLM usually remain unchanged during conversation**. Additional training or fine-tuning is possible as a separate process, but normal chatting does not update the model permanently.

Prompt augmentation gives the model information it did not need to memorize during training.

**Example (fictional):**

```text
SYSTEM INSTRUCTIONS:
Use the supplied evidence. Distinguish observations from confirmed facts.

LOCAL RAG CONTEXT:
A worker reported thread defects on Machine 4.
The report suggested worn tooling; verification is pending.

OPTIONAL WEB CONTEXT:
A retrieved manufacturer's troubleshooting guide, with its source.

USER QUESTION:
Why are Machine 4's bolts failing inspection?
```

The LLM receives the combined prompt and writes an answer. Its weights remain unchanged. The retrieved content is **temporary context**, while the underlying records can remain persistent.

**Takeaway:** Luminesce can grow its knowledge base and replace the main LLM later without losing its stored business experience.

---

## Class 6: How should persistent memory work?

The goal is not only remembering conversations. It is recognizing, preserving, correcting, and reusing valuable workplace knowledge.

### Three useful levels of information

- **Conversation history:** what was said in a session; useful but not automatically verified shared knowledge.
- **Working knowledge:** worker observations, web research, proposed explanations and unconfirmed results.
- **Trusted project knowledge:** verified findings, approved procedures, and authoritative specifications.

**Fictional factory record:**

```text
Project: Fastener Manufacturing
Machine: 4
Problem: Defective threads
Action reported: Replaced cutting tool
Measured result reported: Defects fell from 7% to 2%
Source: Worker observation
Status: Reported; awaiting independent verification
```

### Proposed capture workflow

1. Capture a useful worker report, document, or research finding.
2. Preserve the original source and context.
3. Extract a clear structured knowledge record.
4. Tag project, user or role permissions, time, and verification status.
5. Persist the record on durable storage.
6. Embed/index it with Nomic and FAISS.
7. Retrieve it in future conversations where authorized and relevant.
8. Allow corrections, superseding and removing stale records as appropriate.

Avoid automatically promoting every LLM answer or arbitrary web excerpt to trusted knowledge. A secure, lasting system retains provenance, access boundaries, and correction history.

**Takeaway:** Workers' experience can become lasting organizational knowledge, even though the LLM itself is not continually retrained.

---

## Class 7: Bringing the Luminesce architecture together

### A. Answering a question

```text
Worker / Web UI
       |
       v
FastAPI / Luminesce coordinator
       |
       +-- Local RAG via Nomic / FAISS --> retrieved passages
       |
       +-- Optional web search --------> current source material
       |
       +-- Optional vision model ------> image observations
       |
       v
Prompt assembly (question + relevant context + instructions)
       |
       v
Main Ollama LLM
       |
       v
Answer, with evidence and uncertainty identified
```

### B. Accumulating knowledge

```text
Worker experience / documents / selected web research
                       |
                       v
            Ingestion and review
                       |
                       v
       Persistent original text + metadata
                       |
                       v
               nomic-embed-text
                       |
                       v
              FAISS vector index
                       |
                       v
          Reusable, searchable knowledge
```

Keep **query-time retrieval** separate from **ingestion-time writes**. Instant web augmentation should not imply automatic permanent acceptance of all web findings.

### Our constrained deployment target

- **One GPU:** 16 GB VRAM.
- **System memory:** 16 GB RAM.
- **Internal storage:** 128–256 GB.
- **Optional expansion:** SATA SSD, a sensible home for source documents, metadata, backups, and saved FAISS indexes.
- **Specialized models:** one strong main reasoning/instruction model, one vision model, one embedding model (`nomic-embed-text:latest`).
- **Memory caution:** a model's download size is not its entire runtime memory requirement; the model cache, context, and simultaneously loaded models compete for limited resources.
- **FAISS caution:** saving an index to SSD provides persistence; many ordinary FAISS search indexes still occupy RAM while loaded. Disk capacity does not remove RAM limits.

### Implementation status: distinguish vision from reality

**Already discussed in the Luminesce code and setup:** FastAPI Web UI, Ollama/model selection, vision workflow, web-search integration under development, and a previously explored separate RAG service. We have **not yet confirmed** a finished local-Web-UI RAG integration or automatic persistent worker-learning workflow.

**Proposed future capabilities:** local RAG Web UI retrieval; ingestion of worker discoveries; vetted web research ingestion; project separation; permissions; verification/correction; backups and recovery.

### Development order already chosen

1. **Web search** first, completing and testing the Web UI's augmentation path.
2. **RAG** next, reproducing and integrating local retrieval and persistent knowledge.
3. **Crawling** afterward, as a controlled way to collect useful external sources, not an excuse to save the entire web indiscriminately.

**Architectural principle:** Luminesce is the lasting application and knowledge system. The Ollama chat/vision models are replaceable components. Knowledge and provenance must survive changes to either of those models.

---

## One-page glossary

- **LLM:** a language model that generates responses using its trained weights and supplied context.
- **RAG:** a retrieve-then-generate approach that augments LLM prompts with external information.
- **Chunk:** a smaller passage of source text prepared for indexing/retrieval.
- **Embedding:** a numerical representation of content, used for similarity search.
- **Nomic:** our embedding-model baseline that creates text vectors.
- **NumPy:** Python library for numerical arrays and operations.
- **FAISS:** library that indexes/searches vectors, not a standalone knowledge-verification system.
- **Top-K:** number of closest matches requested from a vector search.
- **Metadata:** context such as source, project, date, permissions, and verification state.
- **Ingestion:** preparing and adding source information to persistent searchable knowledge.
- **Prompt augmentation:** giving an LLM additional relevant context at answer time.
- **Fine-tuning:** a separate training process that changes model weights.
- **Persistent memory:** durable records and retrieval indexes maintained across sessions/restarts.

## References for further reading

- [IBM: Retrieval-Augmented Generation architecture](https://www.ibm.com/think/architectures/patterns/genai-rag)
- [FAISS: official repository and explanation](https://github.com/facebookresearch/faiss)
- [FAISS: getting started](https://github.com/facebookresearch/faiss/wiki/Getting-started)
- [Nomic documentation: embeddings and retrieval](https://docs.nomic.ai/atlas/embeddings-and-retrieval/generate-embeddings)
- [Ollama: nomic-embed-text](https://ollama.com/library/nomic-embed-text)
- [OWASP: RAG Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html)

*These are classroom/design notes, not a hardware benchmark or a validated implementation specification. Verify active Luminesce module paths, model behavior, data schemas and tests against the source code before implementation.*
