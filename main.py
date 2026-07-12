from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
import uvicorn

from elastic_sync_db import elastic_sync_db, check_sync_needly
from database import session_local, create_tables
from models import Document
from elasticsearch_client import es, check_elasticsearch, create_index

# Pydantic data view
class DocumentCreate(BaseModel):
    text: str
    create_date: Optional[datetime] = None
    rubrics: List[str]

class DocumentResponse(BaseModel):
    id: int
    text: str
    create_date: datetime
    rubrics: List[str]
    model_config = ConfigDict(from_attributes=True)

class SearchResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int

# Start app
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Start")
    create_tables()
    if check_elasticsearch():
        create_index()
    yield

# FastAPI app
app = FastAPI(
    title="Поиск документов",
    description="Elasticsearch поиск",
    version="1.0.0",
    lifespan=lifespan
)

# DB
def get_db():
    db= session_local()
    try:
        yield db
    finally:
        db.close()

# API endpoints
@app.get("/search/", response_model=SearchResponse)
def search_document(
    query: str = Query(..., min_length=1, description="Поисковый запрос"),
    limit: int = Query(20, ge=1, le=100, description="Количество результатов"),
    db: Session = Depends(get_db)
):
    try:
        response = es.search(
            index="documents",
            body={
                "query": {
                    "match": {
                        "text": {
                            "query": query,
                            "fuzziness": "AUTO"
                        }
                    }
                },
                "size": limit
            }
        )
        hits = response["hits"]["hits"]
        doc_ids = []
        for hit in hits:
            source = hit["_source"]
            doc_ids.append(source["id"])
    except Exception as ex:
        print(f"ES error: {ex}")
        doc_ids = []

    if not doc_ids:
        return {"documents": [], "total": 0}
    
    docs = db.query(Document).filter(Document.id.in_(doc_ids)).all()

    docs.sort(key=lambda x: x.create_date, reverse=True)

    return {
        "documents": [DocumentResponse.model_validate(doc) for doc in docs],
        "total": len(docs)
    }

@app.delete("/documents/{doc_id}")
def delete_document(doc_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Документ не найден")
    db.delete(document)
    db.commit()

    try:
        es.delete(index="documents", id=doc_id)
    except Exception as ex:
        print(f"ES delete error: {ex}")

    return {"message": f"Документ {doc_id} успешно удалён"}

@app.get("/health")
def health_check():
    return{
        "status": "healthy",
        "elasticsearch": es.ping()
    }

@app.post("/sync")
def sync_elasticsearch():
    try:
        elastic_sync_db()
        return {"message": "Синхронизация успешна"}
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex))

if __name__ == "__main__":
    if check_sync_needly():
        elastic_sync_db()
    uvicorn.run(app, host="0.0.0.0", port=8000)