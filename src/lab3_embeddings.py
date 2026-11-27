"""Laboratorio 3: generar embeddings de documentos con un deployment real."""
from pgvector.psycopg import register_vector
from pgvector import Vector
from .config import connect, embedding

def main():
    with connect() as conn:
        register_vector(conn)
        
        with conn.cursor() as cur:
            cur.execute("SELECT id,title,content,category FROM knowledge.documents ORDER BY id")
            documents=cur.fetchall()
            
            if not documents: 
                raise RuntimeError('Ejecuta primero python -m src.lab1_crud')
            
            for doc_id,title,content,category in documents:
                # Para demo, un fragmento por documento. En un RAG real aplicar chunking semántico.
                vec=Vector(embedding(f'{title}\n{content}'))
                
                cur.execute("""INSERT INTO knowledge.chunks(document_id,chunk_number,content,category,embedding)
                VALUES (%s,0,%s,%s,%s)
                ON CONFLICT(document_id,chunk_number) DO UPDATE SET content=excluded.content,
                category=excluded.category,embedding=excluded.embedding""",(doc_id,content,category,vec))
                
                print('Embedding:',title)
            cur.execute("ANALYZE knowledge.chunks")
    
    print('Embeddings reales almacenados.')

if __name__ == '__main__': 
    main()
