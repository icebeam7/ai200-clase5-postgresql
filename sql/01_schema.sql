CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS knowledge;

CREATE TABLE IF NOT EXISTS knowledge.documents (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_key TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT NOT NULL,
    department TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS documents_category_department_idx ON knowledge.documents(category, department);
CREATE INDEX IF NOT EXISTS documents_metadata_gin_idx ON knowledge.documents USING GIN(metadata);

-- La dimensión del embedding debe coincidir con el modelo; aquí usamos text-embedding-3-small con 1536.
CREATE TABLE IF NOT EXISTS knowledge.chunks (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id BIGINT NOT NULL REFERENCES knowledge.documents(id) ON DELETE CASCADE,
    chunk_number INTEGER NOT NULL,
    content TEXT NOT NULL,
    category TEXT NOT NULL,
    embedding vector(1536),
    UNIQUE(document_id, chunk_number)
);

CREATE INDEX IF NOT EXISTS chunks_doc_idx ON knowledge.chunks(document_id);
CREATE INDEX IF NOT EXISTS chunks_category_idx ON knowledge.chunks(category);
