"""Laboratorio 2: examinar índices, JSONB y planes de ejecución."""
from .config import connect

def main():
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT indexname,indexdef FROM pg_indexes WHERE schemaname='knowledge' ORDER BY indexname")
            
            for name,definition in cur.fetchall(): 
                print(name,'=>',definition)
            
            cur.execute("SELECT title FROM knowledge.documents WHERE metadata @> %s::jsonb", ('{"course":"AI-200"}',))
            print('Coincidencias JSONB:',len(cur.fetchall()))
            
            cur.execute("EXPLAIN (ANALYZE, BUFFERS) SELECT id FROM knowledge.documents WHERE category=%s AND department=%s",('vector','ai'))
            print('\n'.join(row[0] for row in cur.fetchall()))

if __name__ == '__main__': 
    main()
