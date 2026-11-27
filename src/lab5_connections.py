"""Comparar apertura por consulta y pool persistente en una instancia REAL."""
import argparse, statistics, time
from psycopg_pool import ConnectionPool
from .config import connect, pg_kwargs

def percentile(values,p):
    values=sorted(values);return values[min(len(values)-1,max(0,int((len(values)-1)*p)))]

def main():
    ap=argparse.ArgumentParser();
    ap.add_argument('--port',type=int,default=5432);
    ap.add_argument('--runs',type=int,default=20)
    args=ap.parse_args();
    
    durations=[]

    for _ in range(args.runs):
        t=time.perf_counter()

        with connect(port=args.port) as conn:
            with conn.cursor() as cur: 
                cur.execute('SELECT 1');
                assert cur.fetchone()[0]==1

        durations.append((time.perf_counter()-t)*1000)

    print(f'Puerto {args.port}; conexión nueva: p50={statistics.median(durations):.1f}ms p95={percentile(durations,.95):.1f}ms')

    kwargs=pg_kwargs(args.port);kwargs.pop('prepare_threshold',None)
    pool=ConnectionPool(conninfo='',kwargs=kwargs,min_size=1,max_size=4,open=True)

    with pool:
        pool.wait(timeout=20);durations=[]
        for _ in range(args.runs):
            t=time.perf_counter()

            with pool.connection() as conn:
                with conn.cursor() as cur: cur.execute('SELECT 1');assert cur.fetchone()[0]==1

            durations.append((time.perf_counter()-t)*1000)

        print(f'Puerto {args.port}; pool Python: p50={statistics.median(durations):.1f}ms p95={percentile(durations,.95):.1f}ms')

    print('No confundir pooling del cliente con PgBouncer del servidor. Compara ambos puertos y supervisa métricas.')

if __name__=='__main__':
    main()
