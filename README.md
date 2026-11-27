# AI-200 - Clase 5 — Azure Database for PostgreSQL, pgvector y RAG

Repositorio con **cinco laboratorios progresivos** para Azure Database for PostgreSQL Flexible Server. Se insertan documentos técnicos, se crean embeddings con un modelo de Microsoft Foundry y se consulta PostgreSQL con `psycopg`.

> Todos los comandos `az` están escritos en esta guía, para ejecutarlos **uno por uno**. No hay scripts Bash para aprovisionamiento. Azure Portal se utiliza solo para inspeccionar y comprobar. En producción se recomienda conectividad privada y autenticación Microsoft Entra.

## Ruta y objetivos

| Práctica | Tema | Archivo |
|---|---|---|
| 1 | Conexión, consultas SDK y CRUD | [labs/01-conexion-consultas.md](labs/01-conexion-consultas.md) |
| 2 | Modelo relacional, `jsonb`, índices B-tree y GIN | [labs/02-esquemas-indices.md](labs/02-esquemas-indices.md) |
| 3 | Embeddings, pgvector, búsqueda exacta, HNSW/IVFFlat, medición | [labs/03-pgvector-indexes.md](labs/03-pgvector-indexes.md) |
| 4 | Recuperación semántica, filtros de metadatos, RAG real | [labs/04-rag-foundry.md](labs/04-rag-foundry.md) |
| 5 | Recursos, memoria y optimización de conexiones, PgBouncer | [labs/05-pgbouncer-tuning.md](labs/05-pgbouncer-tuning.md) |

### Arquitectura

```mermaid
flowchart LR
  S[Documentos técnicos JSON] --> PG[(PostgreSQL Flexible Server)]
  S --> E[Microsoft Foundry Embeddings]
  E --> V[(pgvector · chunks)]
  Q[Pregunta] --> EQ[Embedding pregunta]
  EQ --> V
  V --> F[SQL + filtros metadata]
  F --> L[LLM de Foundry]
  L --> R[Respuesta con fuentes]
```

## Requisitos

- Cuenta Azure y permisos para `az group create`, `az postgres flexible-server create` y recursos de Foundry.
- Azure CLI actualizado (`az version`), Python 3.11+
- Línea de comandos `psql`. Descarga [aquí](https://www.postgresql.org/download/).
- Crearemos dos modelos de Microsoft Foundry con API compatible con Azure OpenAI: **modelo de embeddings** (`text-embedding-3-small` con **1536** dimensiones) y **modelo chat** (por ejemplo `gpt-4o-mini`). Los modelos, SKU y disponibilidad dependen de región y cuota.
- Acceso a endpoint `https://<recurso>.openai.azure.com/` y permisos RBAC apropiados (por ejemplo `Cognitive Services OpenAI User` para credenciales Microsoft Entra). 
- Un Flexible Server **General Purpose** para practicar PgBouncer. Burstable **no** admite el PgBouncer integrado. El SKU de ejemplo debe estar disponible en tu región. Todos los recursos pueden generar costos; elimina el grupo al finalizar.

## 1. Despliegue paso a paso en Azure CLI

Estos comandos están pensados para una terminal **Bash interactiva** (Cloud Shell también funciona). 

**Autenticar y seleccionar suscripción**

```bash
az login
```

**Definir variables** (modifica sufijo para garantizar nombre global único):

```bash
RG="rg-ai200-postgres"
```

```bash
LOCATION="northeurope"
```

```bash
SUFFIX="$(date +%s)$RANDOM"
PGSERVER="pgai200$SUFFIX"
```

```bash
PGADMIN="pgadmin"
```

```bash
PGDB="ai200rag"
```

```bash
read -rsp "Contraseña temporal para PostgreSQL: " PGPASSWORD; echo
```

**Crear grupo de recursos**

```bash
az group create --name "$RG" --location "$LOCATION"
```

**Crear el servidor General Purpose**. 

Verifica disponibilidad del SKU a usar:

```bash
az postgres flexible-server list-skus --location "$LOCATION" --output table
```

```bash
PGSKU="Standard_D2ds_v6"
```

Crea el recurso:

```bash
az postgres flexible-server create \
  --resource-group "$RG" \
  --name "$PGSERVER" \
  --location "$LOCATION" \
  --admin-user "$PGADMIN" \
  --admin-password "$PGPASSWORD" \
  --version 16 \
  --tier GeneralPurpose \
  --sku-name "$PGSKU" \
  --storage-size 128 \
  --public-access enabled
```

Elige red pública. Agregaremos explícitamente la regla de firewall en el siguiente comando. 

**Autorizar solamente tu IP pública**

```bash
MY_IP=$(curl -fsS https://ipinfo.io/ip)
```

```bash
az postgres flexible-server firewall-rule create \
  --resource-group "$RG" --server-name "$PGSERVER" \
  --name "allow-ip" --start-ip-address "$MY_IP" --end-ip-address "$MY_IP"
```

Si ejecutas Python desde Cloud Shell, la IP saliente puede cambiar; para resultados reproducibles utiliza la misma máquina de desarrollo con la IP autorizada.

**Crear base de datos**

```bash
az postgres flexible-server db create \
  --resource-group "$RG" --server-name "$PGSERVER" --name "$PGDB"
```

**Permitir la extensión `vector` de PostgreSQL**:

```bash
az postgres flexible-server parameter set \
  --resource-group "$RG" --server-name "$PGSERVER" \
  --name azure.extensions --value "vector"
```

**Comprobar estado y parámetros**

```bash
az postgres flexible-server show --resource-group "$RG" --name "$PGSERVER" --output table
```

```bash
az postgres flexible-server parameter show --resource-group "$RG" --server-name "$PGSERVER" --name azure.extensions --output json
```

**Crear recursos de Foundry**

```bash
FOUNDRY_ACCOUNT="ai200-foundry-${SUFFIX}"
FOUNDRY_PROJECT="ai200-project-${SUFFIX}"

FOUNDRY_MODEL="text-embedding-3-small"
FOUNDRY_MODEL_VERSION="1"

FOUNDRY_GPT_MODEL="gpt-5.4"
FOUNDRY_GPT_MODEL_VERSION="2026-03-05"

az cognitiveservices account create \
  --name "$FOUNDRY_ACCOUNT" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --kind "AIServices" \
  --sku "S0" \
  --custom-domain "$FOUNDRY_ACCOUNT" \
  --assign-identity

az cognitiveservices account project create \
  --name "$FOUNDRY_ACCOUNT" \
  --resource-group "$RG" \
  --project-name "$FOUNDRY_PROJECT" \
  --location "$LOCATION"

az cognitiveservices account deployment create \
  --name "$FOUNDRY_ACCOUNT" \
  --resource-group "$RG" \
  --deployment-name "$FOUNDRY_MODEL" \
  --model-name "$FOUNDRY_MODEL" \
  --model-version "$FOUNDRY_MODEL_VERSION" \
  --model-format OpenAI \
  --sku-capacity 50 \
  --sku-name GlobalStandard

az cognitiveservices account deployment create \
  --name "$FOUNDRY_ACCOUNT" \
  --resource-group "$RG" \
  --deployment-name "$FOUNDRY_GPT_MODEL" \
  --model-name "$FOUNDRY_GPT_MODEL" \
  --model-version "$FOUNDRY_GPT_MODEL_VERSION" \
  --model-format OpenAI \
  --sku-capacity 150 \
  --sku-name GlobalStandard
```

Para asignar acceso al usuario actual, obtén los datos siguientes:

Consulta el identificador de la suscripción activa:

```bash
az account show --query id -o tsv
```

Consulta el identificador del usuario que inició sesión:

```bash
USER_OBJECT_ID=$(az ad signed-in-user show --query id -o tsv)
```

Consulta el identificador ARM del recurso Foundry:

```bash
ARM_ID=$(az cognitiveservices account show --resource-group $RG --name $FOUNDRY_ACCOUNT --query id --output tsv)
```

Asignación de rol **por el propietario del recurso**, reemplazando valores:

Asigna al usuario el rol de acceso a inferencia de OpenAI:

```bash
az role assignment create --assignee-object-id "$USER_OBJECT_ID" --assignee-principal-type User --role "Cognitive Services OpenAI User" --scope "$ARM_ID"
```


**Crear archivos de entorno locales**:

Entorno:

```bash
python3 -m venv .venv
```

Activarlo:

```bash
source .venv/bin/activate
```

Instalar librerías de Python:

```bash
pip install -r requirements.txt
```

Copiar archivo base:

```bash
cp .env.example .env
```

Edita `.env` sin subirlo a Git. Configura o verifica:

- `PGHOST=<nombre>.postgres.database.azure.com` (no `postgresql.database.azure.com`).
- `PGUSER=pgadmin`
- `PGPASSWORD`
- `PGDATABASE=ai200rag`.
- `EMBEDDING_DIMENSIONS=1536`, porque `sql/01_schema.sql` usa `vector(1536)`.
- `AZURE_OPENAI_ENDPOINT` del recurso de Foundry y los **nombres de modelos** de embeddings y chat. 

**Probar conexión y crear esquema**. `psql` requiere contraseña. Se evita incluirla directamente en el comando:

Define variables a usar en la terminal:

```bash
export PGHOST="$PGSERVER.postgres.database.azure.com"
```

```bash
export PGPORT=5432 PGDATABASE="$PGDB" PGUSER="$PGADMIN" PGSSLMODE=require
```

Conéctate a tu servidor y ejecuta un comando (-c) SELECT, cerrando la conexión al finalizar:

```bash
psql -c "SELECT current_database(), current_user, version();"
```

Conéctate al servidor, definiendo variables internas (-v) y ejecutando el script indicado (-f): 

```bash
psql -v ON_ERROR_STOP=1 -f sql/01_schema.sql
```

> **Aviso:** `psql` solicitará contraseña si no existe un método de autenticación configurado. Las variables de Python se leen de `.env`, pero `psql` lee las variables del entorno de la terminal. Si deseas simplificar el laboratorio, usa `PGPASSWORD` temporalmente en la sesión interactiva con precaución y desactiva el historial sensible; nunca lo guardes en el repositorio. Si tu terminal la mantiene en la variable inicial, `export PGPASSWORD` la hace disponible a `psql`.

**0.11. Continúa en orden:** [Práctica 1](labs/01-conexion-consultas.md) → [2](labs/02-esquemas-indices.md) → [3](labs/03-pgvector-indexes.md) → [4](labs/04-rag-foundry.md) → [5](labs/05-pgbouncer-tuning.md).

## Azure Portal:

- PostgreSQL Flexible Server → **Overview**: nombre, región, cómputo y almacenamiento.
- **Databases / Server parameters**: base de datos y parámetros `azure.extensions`, `pgbouncer.enabled`.
- **Monitoring / Metrics**: CPU, memoria, conexiones y métricas de PgBouncer (si se activaron).
- Foundry: comprobar el nombre del deployment, endpoint, dimensión y cuota

## Interfaz web opcional del demo

Además de los scripts de consola, puedes iniciar una interfaz Streamlit **local** con búsqueda semántica, filtro de categorías y RAG real:

```bash
python -m streamlit run src/web_app.py
```

Ejecuta el comando desde la raíz del repositorio y con el entorno virtual activado. Selecciona **Búsqueda semántica** o **RAG con respuesta generada**. La interfaz hace llamadas a la misma base de datos y a los deployments reales configurados en `.env`. No hospeda un backend en Azure; es una aplicación local.

## Limpieza (irreversible)

```bash
az group delete --name "$RG" --yes --no-wait
```

**Cuidado:** si añadiste otros recursos al grupo, también se eliminarán.

## Fuentes oficiales

- [Conexión Python y SDK](https://learn.microsoft.com/en-us/azure/postgresql/connectivity/connect-python)
- [Extensión vector](https://learn.microsoft.com/en-us/azure/postgresql/extensions/how-to-use-pgvector)
- [Optimización pgvector](https://learn.microsoft.com/en-us/azure/postgresql/extensions/how-to-optimize-performance-pgvector)
- [PgBouncer integrado](https://learn.microsoft.com/en-us/azure/postgresql/connectivity/concepts-pgbouncer)
- [Ruta de aprendizaje Microsoft Learn](https://learn.microsoft.com/en-us/training/paths/develop-ai-solutions-azure-database-postgresql/)
