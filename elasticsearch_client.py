from elasticsearch import Elasticsearch
import os
from dotenv import load_dotenv

load_dotenv()

ES_HOST = os.getenv("ES_HOST")
ES_USER = os.getenv("ES_USER")
ES_PASSWORD = os.getenv("ES_PASSWORD")
ES_VERIFY_CERTS = os.getenv("ES_VERIFY_CERTS").lower() == "true"

es = Elasticsearch(
    [ES_HOST],
    basic_auth=(ES_USER, ES_PASSWORD),
    verify_certs=ES_VERIFY_CERTS
)

def check_elasticsearch():
    try:
        if es.ping():
            print("ES OK")
            return True
        else:
            print("ES NE OK")
            return False
    except Exception as ex:
        print(f"ES ERR:{ex}")
        return False
    
def create_index():
    index_name = "documents"
    if es.indices.exists(index=index_name):
        print(f"{index_name} already exist")
        return
    mapping = {
        "mappings": {
            "properties": {
                "id": {"type": "integer"},
                "text":{
                    "type": "text",
                    "analyzer": "russian"
                }
            }
        }
    }
    es.indices.create(index=index_name, body=mapping)
    print(f"{index_name} created")