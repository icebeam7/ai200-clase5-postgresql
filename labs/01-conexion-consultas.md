# Laboratorio 1 - Conexión al SDK y consultas

**Objetivo:** usar `psycopg` para consultar e insertar documentos en Azure Database for PostgreSQL.

1. Completa la preparación de [README](../README.md) y crea las tablas con `psql -v ON_ERROR_STOP=1 -f sql/01_schema.sql`.

2. Inspecciona el esquema:

```bash
psql -c "\dt knowledge.*"
```

3. Carga los 12 documentos originales y observa las consultas parametrizadas del script `src/lab1_crud.py`:

```bash
python -m src.lab1_crud
```

4. Comprueba desde SQL:

```bash
psql -c "SELECT category, count(*) FROM knowledge.documents GROUP BY category ORDER BY category;"
```

```bash
psql -c "SELECT title FROM knowledge.documents WHERE department='ai' ORDER BY title;"
```

**Qué observar:** PostgreSQL permite relaciones y constraints; el código utiliza placeholders `%s`, evitando interpolar entradas del usuario. 

**Comprobación Portal (opcional):** Overview → Databases. Para datos, utiliza `psql` como fuente de verdad.


