# rag-ops

> RAG pipeline benchmarking platform — evaluate chunking strategies, embedding models, and LLMs side by side with a real-time metrics dashboard.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green)
![License](https://img.shields.io/badge/license-MIT-brightgreen)
![Status](https://img.shields.io/badge/status-active-success)

---

## What is rag-ops?

rag-ops is a self-hosted benchmarking platform that answers the question:
**"Which chunking strategy + embedding model + LLM gives me the best RAG quality — and at what cost?"**

It ingests your documents and labeled QA datasets, runs them through configurable RAG pipelines, and surfaces faithfulness, relevancy, latency, and cost metrics across **Claude 3 Haiku**, **GPT-4o mini**, and **Gemini 1.5 Flash** — simultaneously, in a single benchmark run.

---