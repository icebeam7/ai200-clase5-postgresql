# Laboratorio 2 - Modelado, JSONB e índices

**Objetivo:** entender diseño relacional, tipos y efectos de índices B-tree y GIN.

1. Revisa las tablas del archivo `sql/01_schema.sql`, con `BIGINT`, `TEXT`, `TIMESTAMPTZ`, `JSONB`, `vector(1536)` y clave foránea.

2. Ejecuta:

```bash
python -m src.lab2_schema
```

3. Analiza la consulta parametrizada:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id FROM knowledge.documents
WHERE category='vector' AND department='ai';
```

4. Compara la consulta JSONB:

```bash
psql -c "SELECT title FROM knowledge.documents WHERE metadata @> '{"course":"AI-200"}'::jsonb;"
```

5. Examina índices:

```bash
psql -c "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname='knowledge';"
```

Los índices de columnas relacionales y GIN para JSONB atienden filtros distintos. 
Con solo 12 filas, un `Seq Scan` puede ser la opción óptima: **no es un error ni prueba que el índice falle**. Usa tamaños mayores y EXPLAIN para optimizaciones reales.

**Ejercicio (opcional):** identifica las columnas apropiadas para filtros de departamento, fecha y categoría. No indexes todas las columnas por costumbre: se paga en escritura y almacenamiento.
