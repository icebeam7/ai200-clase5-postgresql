# Laboratorio 3 - pgvector, índices y rendimiento

**Objetivo:** generar vectores reales, hacer búsqueda exacta y comparar con índices HNSW e IVFFlat usando métricas de tu servidor.

1. Configura en `.env` el modelo de embeddings (`text-embedding-3-small`, `1536` dimensiones). Si usas Entra, haz `az login` y asigna permiso de invocación a tu cuenta en el recurso de inferencia. Verifica que el recurso tenga cuota disponible.

2. Crea embeddings mediante el modelo y guárdalos en PostgreSQL:

```bash
python -m src.lab3_embeddings
```

3. Ejecuta búsqueda semántica:

```bash
python -m src.lab3_search "¿Qué diferencia hay entre HNSW e IVFFlat?"
```

4. Mide una línea base sin índice vectorial:

```bash
python -m src.lab3_benchmark --runs 10 --k 5
```

Exact: Búsqueda exacta, revisa todos los registros
Indexed: Búsqueda indexada, ANN. Tiempos pueden ser prácticamente idénticos (pocos registros)
Recall: Calidad, se obtiene la precisión de la búsqueda con los 5 mejores resultados devueltos por el índice.

5. Crea HNSW:

```bash
psql -c "CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw_idx ON knowledge.chunks USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);"
```

6. Repite medición real:

```bash
python -m src.lab3_benchmark --runs 10 --k 5
```

7. Observa EXPLAIN (requiere ejecutar un vector de consulta, por ejemplo desde la consola Python):

```bash
psql -c "SELECT indexname FROM pg_indexes WHERE schemaname='knowledge' AND tablename='chunks';"
```

8. Para comparar IVFFlat, elimina primero HNSW:

```bash
psql -c "DROP INDEX IF EXISTS knowledge.chunks_embedding_hnsw_idx;"
```

```bash
psql -c "CREATE INDEX IF NOT EXISTS chunks_embedding_ivf_idx ON knowledge.chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 10);"
```

```bash
python -m src.lab3_benchmark --runs 10 --k 5
```

9. Restaura HNSW si prefieres continuar con él:

```bash
psql -c "DROP INDEX IF EXISTS knowledge.chunks_embedding_ivf_idx;"
```

```bash
psql -c "CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw_idx ON knowledge.chunks USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);"
```

**Importante:** solo hay 12 vectores; el índice puede no mejorar la consulta. Las búsquedas aproximadas necesitan un corpus representativo para comparar de forma significativa. Nunca presentes resultados de 12 documentos como un benchmark de producción. El script reporta p50/p95 y recall@k de las consultas que realiza realmente. En conjuntos pequeños PostgreSQL puede elegir un recorrido secuencial, dando recall 1.0 incluso con índice disponible.

**Discusión:** HNSW tiene costos de construcción y memoria; IVFFlat depende de la cantidad de datos y del parámetro `lists`. Cambiar de modelo de embeddings requiere dimensionamiento e indexación coherentes.
