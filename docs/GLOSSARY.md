# Glossary

Plain-language definitions. Add new terms as they appear.

| Term | Meaning |
|---|---|
| **LLM** | Large Language Model: generates text (e.g. models reachable via OpenRouter). |
| **RAG** | Retrieval-Augmented Generation: fetch relevant documents first, then let the LLM answer using them. |
| **Parsing** | Extracting text/tables from files like PDF or Excel. |
| **Chunk** | A piece of a document (a few sentences to paragraphs) stored and retrieved as a unit. |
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
