# Laboratorio 4 - Búsqueda semántica, filtro y RAG en Foundry

**Objetivo:** recuperar documentos con SQL vectorial, filtrar por categoría y generar una respuesta fundamentada con un modelo real.

1. Verifica que se crearon embeddings en el laboratorio 3.

2. Realiza una búsqueda semántica:

```bash
python -m src.lab3_search "¿Cómo puedo mejorar el rendimiento de las conexiones PostgreSQL?"
```

3. Aplica un filtro de metadatos (`category`, almacenada como columna estructurada):

```bash
python -m src.lab3_search "¿Cómo usar un índice para búsqueda de similitud?" --category vector
```

4. Configura en `.env` el deployment de chat de Foundry y responde usando el contexto recuperado:

```bash
python -m src.lab4_rag "¿Qué ventajas ofrece PgBouncer y cómo se conecta?"
```

5. RAG filtrado:

```bash
python -m src.lab4_rag "¿Qué índices soporta PostgreSQL para vectores?" --category vector
```

**Qué ocurre:** embedding de pregunta → consulta `ORDER BY embedding <=> %s` → filtro SQL opcional → fragmentos recuperados → respuesta del modelo con instrucciones de citar fuentes. No existe una base vectorial separada: el texto y la distancia conviven en PostgreSQL.

**Limitación:** el corpus usa un fragmento por documento y no incluye evaluación automatizada de factualidad. No se debe concluir que el modelo siempre respeta las citas ni que cualquier texto recuperado es confiable. Para producción agrega control de permisos por usuario, evaluación de relevancia y defensa contra prompt injection.
