from sqlalchemy import Column, Integer, String, DateTime, Text, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import declarative_base


Base = declarative_base()


class BaseModel(Base):
    __abstract__ = True

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Document(BaseModel):
    __tablename__ = "documents"

    title = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    chunk_count = Column(Integer, default=0)


class Chunk(BaseModel):
    __tablename__ = "chunks"

    document_id = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    strategy = Column(String, nullable=False)
    chunk_size = Column(Integer)
    chunk_overlap = Column(Integer)


class BenchmarkRun(BaseModel):
    __tablename__ = "benchmark_runs"

    model = Column(String, nullable=False)
    chunking_strategy = Column(String, nullable=False)
    faithfulness_score = Column(Float)
    relevancy_score = Column(Float)
    bleu_score = Column(Float)
    latency_ms = Column(Float)
    throughput = Column(Float)
