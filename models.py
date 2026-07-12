from sqlalchemy import Column, Integer, String, DateTime, ARRAY
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
Base = declarative_base()

class Document(Base):
    __tablename__ = 'documents'

    id = Column(Integer, primary_key=True, index=True)
    text = Column(String, nullable=False)
    create_date = Column(DateTime, nullable=False)
    rubrics = Column(ARRAY(String), nullable=False)