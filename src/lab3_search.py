"""Laboratorio 3/4: similitud coseno, filtros y contexto para RAG."""
import argparse
from pgvector.psycopg import register_vector
from pgvector import Vector
from .config import connect, embedding

def search(question, category=None, k=5):
    vec=Vector(embedding(question))
    with connect() as conn:
        register_vector(conn)
        
        with conn.cursor() as cur:
            cur.execute("""SELECT d.title,c.content,d.category, (c.embedding <=> %s) AS distance
                FROM knowledge.chunks c JOIN knowledge.documents d ON d.id=c.document_id
                WHERE c.embedding IS NOT NULL AND (%s::text IS NULL OR d.category=%s)
                ORDER BY c.embedding <=> %s LIMIT %s""",(vec,category,category,vec,k))
            
            return cur.fetchall()

def main():
    parser=argparse.ArgumentParser();
    
    parser.add_argument('question',nargs='?',default='¿Cómo funciona el índice HNSW?')
    parser.add_argument('--category',default=None);
    parser.add_argument('--k',type=int,default=5)

    args=parser.parse_args()

    for title,content,category,distance in search(args.question,args.category,args.k):
        print(f'{distance:.4f} [{category}] {title}\n  {content[:220]}...')

if __name__ == '__main__': 
    main()
