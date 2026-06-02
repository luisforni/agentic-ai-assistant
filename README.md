# AskOps — Agentic Conversational Assistant

Multi-agent conversational assistant for support operations at scale. Built on LangGraph, FastAPI, and Vertex AI, deployed on GCP/GKE.

## Architecture

```
canal → Pub/Sub → Supervisor (LangGraph StateGraph)
                       │
          ┌────────────┼────────────┐
     KB/RAG Agent  Salesforce    Action
                    Agent         Agent
          │  guardrails (in/out) + Langfuse tracing  │
```

## Stack

| Layer | Technology |
|---|---|
| Orchestration | LangGraph (supervisor-worker FSM) |
| LLM Provider | Vertex AI (Gemini) via `LLMFactory` |
| API | FastAPI + WebSocket (streaming) |
| Messaging | GCP Pub/Sub |
| Observability | Langfuse + structured logging |
| Guardrails | PII detection, jailbreak filter, Pydantic output validation |
| Deploy | GKE + Cloud Run, HPA |
| CRM Integration | Salesforce (mock) |

## Branch Strategy

```
pro ← release ← develop ← feat/*
```

- `pro`: production-ready, tagged releases only
- `release`: release candidates, final QA
- `develop`: integration branch for all features
- `feat/*`: short-lived feature branches off `develop`

## Getting Started

```bash
cp .env.example .env
pip install -e ".[dev]"
uvicorn src.api.main:app --reload
```

## Project Structure

```
src/
├── agents/          # LangGraph agents (supervisor, kb, salesforce, action)
├── api/             # FastAPI app, routes, WebSocket handlers
├── core/            # LLMFactory, config, base classes
├── guardrails/      # Input/output validation layer
└── integrations/    # Pub/Sub, Salesforce, Langfuse clients
tests/
├── unit/
└── integration/
infra/
├── k8s/             # Kubernetes manifests
└── terraform/       # GCP infrastructure
```
