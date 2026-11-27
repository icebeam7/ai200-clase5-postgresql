"""Laboratorio 1: leer y actualizar documentos mediante psycopg."""
import json
from pathlib import Path
from psycopg.rows import dict_row
from .config import connect


def main():
    records=json.loads((Path(__file__).resolve().parent.parent/"data/knowledge.json").read_text(encoding="utf8"))
    
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            for item in records:
                cur.execute("""INSERT INTO knowledge.documents(source_key,title,content,category,department,metadata)
                VALUES (%s,%s,%s,%s,%s,%s::jsonb)
                ON CONFLICT (source_key) DO UPDATE SET title=excluded.title, content=excluded.content,
                category=excluded.category, department=excluded.department, updated_at=now()
                RETURNING id""",(item['source_key'],item['title'],item['content'],item['category'],item['department'],json.dumps({'language':'es','course':'AI-200'})))
    
            cur.execute("SELECT id,title,category FROM knowledge.documents WHERE category=%s ORDER BY id",('vector',))
            print('Documentos filtrados:',json.dumps(cur.fetchall(),ensure_ascii=False,indent=2))
    
            cur.execute("SELECT count(*) AS total FROM knowledge.documents")
            print('Total:',cur.fetchone()['total'])
    
    print('Carga y consultas completadas; la operación se puede repetir sin duplicar documentos.')

if __name__ == '__main__': 
    main()
