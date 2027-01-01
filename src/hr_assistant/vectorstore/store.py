"""PostgreSQL + pgvector: create the table, load chunks, search by similarity.

We use plain SQL with `psycopg` instead of LangChain's pgvector wrapper (decision D-010):
the SQL is short, and reading it teaches what pgvector really does.

Key ideas
- `vector(1024)` is a column type added by the pgvector extension.
- `<=>` is the *cosine distance* operator (0 = identical direction). Similarity = 1 - distance.
- An HNSW index makes the search approximate but fast; with ~45 chunks Postgres will often
  ignore it and scan the whole table, which is exact. `exact=True` forces that for comparison.
"""

import json
from contextlib import contextmanager

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from hr_assistant.core.settings import Settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS chunks (
    id              text PRIMARY KEY,
    content         text NOT NULL,
    metadata        jsonb NOT NULL,
    sensitive       boolean NOT NULL DEFAULT false,
    embedding       vector({dimension}) NOT NULL,
    embedding_model text NOT NULL,
    created_at      timestamptz NOT NULL DEFAULT now(),
    updated_at      timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw
    ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_metadata_gin ON chunks USING gin (metadata);
"""

UPSERT_SQL = """
INSERT INTO chunks (id, content, metadata, sensitive, embedding, embedding_model)
VALUES (%(id)s, %(content)s, %(metadata)s, %(sensitive)s, %(embedding)s, %(model)s)
ON CONFLICT (id) DO UPDATE SET
    content = EXCLUDED.content,
    metadata = EXCLUDED.metadata,
    sensitive = EXCLUDED.sensitive,
    embedding = EXCLUDED.embedding,
    embedding_model = EXCLUDED.embedding_model,
    updated_at = now()
"""

# Both filters are optional: "%(x)s IS NULL OR ..." switches a filter off when x is None.
SEARCH_SQL = """
SELECT id, content, metadata, sensitive, 1 - (embedding <=> %(query)s) AS score
FROM chunks
WHERE (%(include_sensitive)s OR NOT sensitive)
  AND (%(category)s::text IS NULL OR metadata->>'category' = %(category)s)
ORDER BY embedding <=> %(query)s
LIMIT %(k)s
"""


class VectorStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @contextmanager
    def connect(self):
        """One connection per unit of work. Commits on success, rolls back on error."""
        with psycopg.connect(self.settings.database_url, row_factory=dict_row) as conn:
            register_vector(conn)
            yield conn

    def init_schema(self) -> None:
        """Create the extension, table and indexes. Safe to run again."""
        # The extension must exist before register_vector can find the `vector` type.
        with psycopg.connect(self.settings.database_url, autocommit=True) as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        with self.connect() as conn:
            conn.execute(SCHEMA_SQL.format(dimension=int(self.settings.embedding_dimension)))

    def upsert_chunks(self, chunks: list[dict], vectors: list[list[float]], model: str) -> dict:
        """Make the table match `chunks` exactly: insert new, update changed, remove the rest.

        Running it twice gives the same table (idempotent). Chunks that disappeared from the
        input (a document was edited or removed) are removed too, so no stale answer survives.
        """
        if len(chunks) != len(vectors):
            raise ValueError("Need exactly one vector per chunk")
        rows = [
            {
                "id": chunk["id"],
                "content": chunk["text"],
                "metadata": json.dumps(chunk["metadata"]),
                "sensitive": bool(chunk["metadata"].get("sensitive", False)),
                "embedding": Vector(vector),
                "model": model,
            }
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        with self.connect() as conn, conn.cursor() as cur:
            cur.executemany(UPSERT_SQL, rows)
            cur.execute("DELETE FROM chunks WHERE NOT (id = ANY(%s))", ([r["id"] for r in rows],))
            removed = cur.rowcount
        return {"upserted": len(rows), "removed": removed}

    def count(self) -> int:
        with self.connect() as conn:
            return conn.execute("SELECT count(*) AS n FROM chunks").fetchone()["n"]

    def search(
        self,
        query_vector: list[float],
        k: int = 5,
        category: str | None = None,
        include_sensitive: bool = False,
        exact: bool = False,
    ) -> list[dict]:
        """The k most similar chunks, best first. Each has id, content, metadata, score."""
        params = {
            "query": Vector(query_vector),
            "k": k,
            "category": category,
            "include_sensitive": include_sensitive,
        }
        with self.connect() as conn:
            if exact:  # for experiments: forbid the index so the search scans every row
                conn.execute("SET LOCAL enable_indexscan = off")
            rows = conn.execute(SEARCH_SQL, params).fetchall()
        return [{**row, "score": float(row["score"])} for row in rows]

    def list_documents(self, include_sensitive: bool = False) -> list[dict]:
        """One row per source file: name, category, title, number of chunks."""
        sql = """
            SELECT metadata->>'file_name' AS file_name, metadata->>'category' AS category,
                   metadata->>'title' AS title, count(*) AS chunks
            FROM chunks WHERE (%s OR NOT sensitive)
            GROUP BY 1, 2, 3 ORDER BY 1
        """
        with self.connect() as conn:
            return conn.execute(sql, (include_sensitive,)).fetchall()

    def ping(self) -> bool:
        """True if the database answers. Used by the health check."""
        try:
            with psycopg.connect(self.settings.database_url, connect_timeout=3) as conn:
                conn.execute("SELECT 1")
            return True
        except psycopg.Error:
            return False
