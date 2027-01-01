# Glossary

Plain-language definitions. Add new terms as they appear.

| Term | Meaning |
|---|---|
| **LLM** | Large Language Model: generates text (e.g. models reachable via OpenRouter). |
| **RAG** | Retrieval-Augmented Generation: fetch relevant documents first, then let the LLM answer using them. |
| **Parsing** | Extracting text/tables from files like PDF or Excel. |
| **Chunk** | A piece of a document (a few sentences to paragraphs) stored and retrieved as a unit. |
| **Heading-aware chunking** | Splitting a document where its headings start, instead of every N characters, so each chunk is one section. |
| **Section path** | The chain of headings above a chunk, such as `5. Benefits > Financial`. Added as the first line of the chunk text. |
| **Chunk ID** | Stable name of a chunk, built from the file name and a hash of its content, so reloading never creates duplicates. |
| **Hash (SHA-256)** | A fixed-size fingerprint of some text: the same text always gives the same fingerprint, and any change gives a different one. |
| **Overlap** | Text shared between neighboring chunks so ideas are not cut in half. |
| **Metadata** | Extra info about a chunk: source file, page, sheet, category. |
| **Embedding** | A list of numbers (vector) representing the meaning of a text. |
| **Vector store** | A database that stores embeddings and finds the nearest ones. |
| **pgvector** | PostgreSQL extension that adds vector columns and similarity search. |
| **Similarity / cosine similarity** | How close two vectors are in meaning. |
| **Top-k** | The k most similar chunks returned by a search. |
| **HNSW / IVFFlat** | Index types that make vector search fast (approximate). |
| **Hybrid search** | Combining keyword search and vector search. |
| **Re-ranking** | A second model that reorders retrieved chunks by relevance. |
| **Prompt** | The instructions and context sent to the LLM. |
| **Grounding** | Making answers rely on the retrieved documents. |
| **Hallucination** | A confident but made-up or unsupported answer. |
| **Citation** | A reference to the source file/page used for an answer. |
| **Token** | Unit of text LLMs count (roughly 3/4 of a word); drives cost and limits. |
| **Prompt injection** | Malicious text in input or documents trying to hijack the LLM's instructions. |
| **Faithfulness** | Evaluation measure: is the answer supported by the retrieved context? |
| **Recall@k / hit rate** | Evaluation measure: was the right chunk among the top k? |
| **MRR** | Mean Reciprocal Rank: rewards putting the right chunk near the top. |
| **Idempotent** | Running something twice gives the same result as running it once. |
| **OpenRouter** | A service giving one API for many LLM providers. |
| **FastAPI** | Python web framework for building APIs. |
| **LangChain** | Python library of building blocks for LLM applications. |
| **Virtual environment (venv)** | A private folder of Python packages for one project, so projects don't conflict. |
| **Lockfile (`uv.lock`)** | File recording the exact version of every installed package, for reproducible installs. |
| **`.env` file** | Local, uncommitted file holding secrets (API keys) and settings, loaded into environment variables. |
| **Embedding dimension** | Length of the vector an embedding model returns (1024 for `cohere/embed-multilingual-v3.0`); the pgvector column must match it. |
| **Smoke test** | A minimal check that the basics work (here: one chat call and one embeddings call). |
| **Ruff** | Fast Python linter/formatter that catches errors and enforces consistent style. |
| **pytest** | Python test runner. |
| **uv** | Tool that creates virtual environments and installs pinned dependencies. |
| **Cleaning rule** | A small function (text in, text out) that fixes one known problem, such as `(cid:127)` bullets. Each rule has its own test. |
| **Normalization** | Making equivalent text look the same: spaces, line breaks, special characters. |
| **Interim data** | Files produced between pipeline steps (here `data/interim/`). Generated, not committed, and recreated by running the code. |
| **Sensitive flag** | A metadata field marking records with salary or named-employee data, so access control can use it later. |
| **Reading order** | The order a human reads a page (top to bottom). Extracting prose and tables separately must put them back in this order. |
| **Formula cell** | An Excel cell holding a calculation. If the file was never saved by Excel it has no stored result, so Python reads it as empty. |
| **Regression test** | A test added after a bug, so the same bug cannot return unnoticed (example: the lost `+` sign in `+2`). |
| **Fixture (pytest)** | A helper that builds test data, such as a tiny Excel file, for each test that asks for it. |
| **Editable install** | Installing the project so Python imports `hr_assistant` straight from `src/`, and code changes apply at once. |
| **Embedding** | A list of numbers (here 1024) that represents the meaning of a text. Texts with similar meaning get vectors that point in similar directions. |
| **Cosine similarity** | How much two vectors point the same way: 1 = same direction, 0 = unrelated. Cosine *distance* = 1 - similarity (what pgvector's `<=>` returns). |
| **Batching** | Sending many texts in one API call, which is faster and cheaper than one call per text. |
| **Embedding cache** | A file remembering the vector of each text already embedded, so it is never paid for twice. |
| **pgvector** | A PostgreSQL extension that adds the `vector` column type, distance operators and vector indexes. |
| **HNSW** | A vector index that finds *approximately* the nearest vectors very quickly (a layered graph of neighbours). Approximate = it may rarely miss the true best match. |
| **Upsert** | Insert a row, or update it if its ID already exists. Makes loading repeatable. |
| **Top-k** | The k most similar chunks returned by a search (here k = 5). |
| **Retriever** | The part that turns a question into the most relevant chunks. |
| **Grounding** | Forcing an answer to come from the retrieved documents, with citations, instead of from the model's memory. |
| **Hallucination** | A fluent answer that is not supported by the documents. |
| **System prompt** | The fixed instructions at the start of every LLM call (rules, answer format, refusal sentence). It changes behavior without changing code, but the model may not always obey it. |
| **Prompt injection** | Text (in a question or a document) that tries to give the LLM new instructions. Reduced by treating it as data; never fully removed. |
| **Reasoning model** | A chat model that "thinks" in hidden tokens before answering. Those tokens count against `max_tokens`. |
| **Hit rate (recall@k)** | Share of questions for which a correct source appears in the top k results. |
| **MRR** | Mean reciprocal rank: average of 1 / (rank of the first correct result). 1.0 = always first. |
| **Faithfulness** | Whether every claim of an answer is supported by the retrieved text. |
| **LLM-as-judge** | Using a model to grade answers. Cheap and fast, but imperfect: use it to compare runs and read the failures yourself. |
| **Regression gate** | A check that fails when a score drops below a threshold, so a change cannot silently make things worse. |
| **API key / role** | A secret sent in the `X-API-Key` header. Its role (`employee`, `hr`) decides what the caller may see (see `docs/SECURITY.md`, Access by role). |
| **Rate limiting** | Refusing callers who send too many requests per minute (HTTP 429). |
| **Request ID** | A unique ID on a request, repeated in the response and every log line, so one request can be followed through the logs. |
| **Structured logging** | Logs written as JSON, one object per line, so they can be searched and counted. |
| **Fake / test double** | A stand-in object (here a fake OpenAI client) that makes tests fast, free and repeatable. |
| **CI** | Continuous integration: a server that runs lint and tests on every push. |
| **Streamlit** | A Python library that turns a script into a web page. Here it is the test chat screen (`src/hr_assistant/ui/`). |
| **Session state** | Streamlit's per-browser-tab memory. The chat history lives there, and it is lost when the page is reloaded. |
| **AppTest** | Streamlit's test helper: it runs an app in-process with no browser, lets a test type into widgets and read what was drawn. |
