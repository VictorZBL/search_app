from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Document
from elasticsearch_client import es
from database import DATABASE_URL

engine = create_engine(DATABASE_URL)
session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def check_sync_needly():
    try:
        db = session_local()
        db_count = db.query(Document).count()
        es_count = es.count(index="documents")["count"]
        if db_count == es_count:
            return False
        else:
            return True
    except Exception as ex:
        print(f"Error check sync status: {ex}")
        return True

def elastic_sync_db():
    db = session_local()
    try:
        docs = db.query(Document).all()
        success_count = 0
        error_count = 0
        for doc in docs:
            try:
                es.index(
                    index="documents",
                    id=doc.id,
                    body={
                        "id": doc.id,
                        "text": doc.text
                    }
                )
                success_count +=1
                if success_count % 100 == 0:
                    print(f"{success_count} synced")
            except Exception as ex:
                error_count += 1
                print(f"Sync err doc {doc.id}: {ex}")
        print("Sync end")
        print(f"Errors: {error_count}")
    finally:
        db.close()
