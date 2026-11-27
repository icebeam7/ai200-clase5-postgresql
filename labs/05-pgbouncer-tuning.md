# Laboratorio 5 - Recursos, memoria y conexión eficiente

**Objetivo:** investigar parámetros de CPU/memoria/almacenamiento y comparar conexiones a PostgreSQL y PgBouncer integrado.

1. Comprueba el tier actual desde Azure CLI:

```bash
az postgres flexible-server show --resource-group "$RG" --name "$PGSERVER" --query "{sku:sku,storage:storage,version:version}" --output json
```

2. Inspecciona parámetros. No modifiques todos sin evaluar carga y memoria disponible:

```bash
az postgres flexible-server parameter show --resource-group "$RG" --server-name "$PGSERVER" --name work_mem --output json
```

```bash
az postgres flexible-server parameter show --resource-group "$RG" --server-name "$PGSERVER" --name maintenance_work_mem --output json
```

3. Consulta extensión e índices:

```bash
psql -c "SELECT extname, extversion FROM pg_extension WHERE extname='vector';"
```

```bash
psql -c "SELECT pg_size_pretty(pg_total_relation_size('knowledge.chunks')) AS table_and_index_size;"
```

4. **Habilita PgBouncer** (solo General Purpose o Memory Optimized; no Burstable):

```bash
az postgres flexible-server parameter set --resource-group "$RG" --server-name "$PGSERVER" --name pgbouncer.enabled --value true
```

5. Confirma:

```bash
az postgres flexible-server parameter show --resource-group "$RG" --server-name "$PGSERVER" --name pgbouncer.enabled --output json
```

6. Contrasta conexión directa y conexión al pooler integrado (misma máquina, mismo servidor):

```bash
python -m src.lab5_connections --port 5432 --runs 20
```

```bash
python -m src.lab5_connections --port 6432 --runs 20
```

`lab5_connections.py` compara el tiempo de ejecutar `SELECT 1` en PostgreSQL de dos maneras:

1. **Conexión nueva:** abre y cierra una conexión para cada consulta.
2. **Pool de Python:** reutiliza conexiones de un pool de entre 1 y 4 conexiones.

Luego, muestra los tiempos en milisegundos como **p50** (mediana) y **p95**. El tiempo de creación inicial del pool no se incluye en sus mediciones. Las pruebas son secuenciales, no simulan varios usuarios simultáneos.

7. Opcional: habilita métricas del pooler para consultarlas en Azure Monitor:

```bash
az postgres flexible-server parameter set --resource-group "$RG" --server-name "$PGSERVER" --name metrics.pgbouncer_diagnostics --value on
```

> **Nota:** verifica nombres/valores admitidos mediante `az postgres flexible-server parameter show` para la versión de servidor. Algunas versiones expresan booleanos como `on`/`off`. Si tienes errores de consulta con pooling transaccional, revisa la compatibilidad de prepared statements; el driver del repositorio utiliza `prepare_threshold=None`.

**Interpretación:** el experimento mide realmente conexión nueva y pooling del cliente (`psycopg_pool`) en ambos puertos. No presupongas que 6432 será siempre más rápido; PgBouncer mejora especialmente el uso de muchas conexiones de corta duración o inactivas, mientras que un pool persistente del cliente reduce la creación de conexiones. Concurrencia y condiciones reales determinan la ganancia.

**Comprobación Portal:** PostgreSQL Flexible Server → Monitoring → Metrics, observar CPU, memoria, conexiones y métricas PgBouncer activadas. No es necesario realizar cambios desde el portal.
