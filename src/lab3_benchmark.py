"""Medición real de latencia y recall contra búsqueda exacta. Sin datos simulados."""
import argparse, statistics, time
from pgvector.psycopg import register_vector
from pgvector import Vector
from .config import connect, embedding


def ids_for(conn,vec,mode,k):
    with conn.cursor() as cur:
        if mode == 'exact':
            cur.execute('SET LOCAL enable_indexscan = off')
        else:
            cur.execute('SET LOCAL hnsw.ef_search = 80')
            cur.execute('SET LOCAL ivfflat.probes = 5')
        
        start=time.perf_counter()
        
        cur.execute('SELECT id FROM knowledge.chunks WHERE embedding IS NOT NULL ORDER BY embedding <=> %s LIMIT %s',(vec,k))
        
        ids=[r[0] for r in cur.fetchall()]
        
        return ids,(time.perf_counter()-start)*1000

def main():
    ap=argparse.ArgumentParser();
    ap.add_argument('--runs',type=int,default=10);
    ap.add_argument('--k',type=int,default=5)
    a=ap.parse_args(); 
    
    q=Vector(embedding('Optimizar consultas vectoriales de PostgreSQL'))
    
    with connect() as conn:
        register_vector(conn)

        with conn.cursor() as cur:
            cur.execute('SELECT count(*) FROM knowledge.chunks WHERE embedding IS NOT NULL')

            count=cur.fetchone()[0]

        if count < a.k: 
            raise RuntimeError('Crea embeddings primero; el corpus debe tener al menos k elementos.')
        
        exact_times=[];
        approx_times=[];
        recalls=[]
        
        for _ in range(a.runs):
            with conn.transaction():
                exact,ms=ids_for(conn,q,'exact',a.k);exact_times.append(ms)
        
            with conn.transaction():
                approx,ms=ids_for(conn,q,'indexed',a.k);approx_times.append(ms)
        
            recalls.append(len(set(exact)&set(approx))/len(set(exact)))
    
    for name,arr in [('exact',exact_times),('indexed',approx_times)]:
        print(f'{name}: p50={statistics.median(arr):.2f}ms p95={sorted(arr)[max(0,int(.95*len(arr))-1)]:.2f}ms')
    
    print(f'recall@{a.k}={statistics.mean(recalls):.3f}; corpus={count}; repeticiones={a.runs}')
    
    if count<1000: 
        print('ADVERTENCIA: dataset pequeño, índices aproximados podrían ser más lentos; los resultados no son extrapolables.')
if __name__=='__main__':
    main()
