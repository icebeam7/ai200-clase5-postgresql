import os
from contextlib import contextmanager
from dotenv import load_dotenv
import psycopg

load_dotenv()


def pg_kwargs(port=None):
    host = os.getenv("PGHOST", "")
    
    if not host or host.startswith("REEMPLAZAR"):
        raise RuntimeError("Configura PGHOST en .env")
    
    password = os.getenv("PGPASSWORD", "")
    
    if os.getenv("PG_AUTH", "password").lower() == "entra":
        from azure.identity import DefaultAzureCredential
        password = DefaultAzureCredential().get_token("https://ossrdbms-aad.database.windows.net/.default").token
    elif not password or password == "REEMPLAZAR":
        raise RuntimeError("Configura PGPASSWORD o PG_AUTH=entra")
    
    return dict(host=host, port=int(port or os.getenv("PGPORT", 5432)), dbname=os.getenv("PGDATABASE", "ai200rag"), user=os.getenv("PGUSER", "pgadmin"), password=password, sslmode=os.getenv("PGSSLMODE", "require"), connect_timeout=15, prepare_threshold=None)


def connect(port=None, *, autocommit=False):
    return psycopg.connect(**pg_kwargs(port), autocommit=autocommit)


def ai_client():
    from openai import OpenAI
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider
    
    endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", "")
    
    if not endpoint.startswith("https://") or "REEMPLAZAR" in endpoint:
        raise RuntimeError("Configura AZURE_OPENAI_ENDPOINT en .env")

    params=dict(base_url=endpoint)
    key=os.getenv("AZURE_OPENAI_API_KEY", "")
    
    if key:
        print("Using API key for Azure OpenAI")
        params["api_key"] = key
    else:
        params["api_key"] = get_bearer_token_provider(DefaultAzureCredential(), 'https://ai.azure.com/.default')
    
    return OpenAI(**params)


def embedding(text):
    client = ai_client()
    
    model = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
    
    dimensions = int(os.getenv("EMBEDDING_DIMENSIONS", "1536"))
    
    response = client.embeddings.create(model=model, input=text, dimensions=dimensions)
    
    vector = response.data[0].embedding
    
    if len(vector) != dimensions:
        raise ValueError(f"Dimensiones recibidas {len(vector)} != {dimensions}")
    
    return vector
