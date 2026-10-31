# Astra

Astra is a customer-support application built using LangGraph and Azure OpenAI.
It processes incoming customer requests through an 11-stage workflow, combining language-model-based processing with structured workflow orchestration.

This repository contains the workflow implementation, configuration, integrations and interactive demo.

## Contents

- [How it works](#how-it-works)
- [The 11 stages](#the-11-stages)
- [What the model handles vs. what the workflow handles](#what-the-model-handles-vs-what-the-workflow-handles)
- [Setup](#setup)
- [Running the demo](#running-the-demo)
- [Using the agent directly](#using-the-agent-directly)
- [Configuration](#configuration)
- [Project structure](#project-structure)

## How it works

A request enters as a `CustomerPayload` (customer name, email, query, priority, ticket ID).
LangGraph then moves that payload through the stages below in order, and each stage writes its output back onto the payload rather than passing values along separately.
Because state accumulates in one place, a later stage can read anything an earlier stage produced - `CREATE`, for example, reads the knowledge-base results from `RETRIEVE` and the escalation decision from `DECIDE`.

Each stage is declared in `config/agent_config.yaml` with a mode and a list of abilities.
Abilities are dispatched through an ability router to one of two MCP server types: `COMMON` for local processing and `ATLAS` for operations that would reach an external system.
The router ships with mock implementations, so the whole workflow runs end to end without any external services configured.

```mermaid
graph TD
    A[Customer request] --> B[INTAKE]
    B --> C[UNDERSTAND]
    C --> D[PREPARE]
    D --> E[ASK]
    E --> F[WAIT]
    F --> G[RETRIEVE]
    G --> H[DECIDE]
    H --> I[UPDATE]
    I --> J[CREATE]
    J --> K[DO]
    K --> L[COMPLETE]
    L --> M[Response]
```

## The 11 stages

| # | Stage | Mode | What it does |
|---|-------|------|--------------|
| 1 | `INTAKE` | deterministic | Accepts the incoming payload and records it. |
| 2 | `UNDERSTAND` | deterministic | Parses the request text and extracts entities from it. |
| 3 | `PREPARE` | deterministic | Normalises fields, enriches the record, and computes flags. |
| 4 | `ASK` | human interaction | Generates a clarifying question when the request is underspecified. |
| 5 | `WAIT` | deterministic | Extracts the answer to that question and stores it. |
| 6 | `RETRIEVE` | deterministic | Searches the knowledge base and stores the matches. |
| 7 | `DECIDE` | non-deterministic | Scores candidate solutions and decides whether to escalate. |
| 8 | `UPDATE` | deterministic | Applies ticket updates and closes the ticket when appropriate. |
| 9 | `CREATE` | deterministic | Generates the customer-facing response. |
| 10 | `DO` | deterministic | Executes API calls and triggers notifications. |
| 11 | `COMPLETE` | deterministic | Emits the final payload. |

The mode comes from each stage's `mode` field in `config/agent_config.yaml`.
`DECIDE` is the only stage declared non-deterministic: it is the one asked to weigh options and choose, so its output is not expected to be reproducible for a given input. The deterministic stages are sequenced by the workflow even where an individual ability calls the model.

## What the model handles vs. what the workflow handles

The split matters for reasoning about cost and failure, so it is worth stating plainly.

**The language model is called for** parsing request text and extracting entities (`UNDERSTAND`), forming clarifying questions and interpreting the replies (`ASK`, `WAIT`), scoring solutions and the escalation decision (`DECIDE`), and generating the response text (`CREATE`).

**The workflow handles everything else without a model call:** stage sequencing and state transitions, payload validation at intake, field normalisation and flag computation, knowledge-base search, ticket lifecycle and SLA fields, API calls and notifications, and assembling the final output.

So the model is used for language work - understanding, judging and writing - while the orchestration, data handling and side effects stay in ordinary code where they can be tested and reasoned about directly.

## Setup

**Prerequisites:** Python 3.11+, and an Azure OpenAI or OpenAI deployment for the model-backed stages.

```bash
git clone https://github.com/Abhilash-3107/Astra.git
cd Astra

python -m venv .venv
source .venv/bin/activate      # Windows: source .venv/Scripts/activate

pip install -r requirements.txt
```

Copy the environment template and fill in your credentials:

```bash
cp config/env.example .env
```

The client auto-detects Azure when `AZURE_OPENAI_ENDPOINT` is set; otherwise it uses the standard OpenAI configuration. Use one or the other, not both.

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | API key, for standard OpenAI. |
| `AZURE_OPENAI_ENDPOINT` | Resource endpoint; setting this selects Azure. |
| `AZURE_OPENAI_API_KEY` | API key, for Azure OpenAI. |
| `AZURE_OPENAI_DEPLOYMENT` | Deployment name. |
| `AZURE_OPENAI_API_VERSION` | API version. |
| `OPENAI_MODEL` | Model to use (default `gpt-4o-mini`). |
| `ATLAS_SERVER_URL` | External-integration MCP server, when not using mocks. |
| `COMMON_SERVER_URL` | Local-processing MCP server, when not using mocks. |

## Running the demo

```bash
source load_env.sh
python run_demo.py
```

This starts a Streamlit interface on `http://localhost:8501` with pre-built scenarios, showing each stage's output as the workflow runs.

## Using the agent directly

```python
from src.customer_support_agent.core.agent import CustomerSupportAgent
from src.customer_support_agent.models.payload import CustomerPayload, TicketPriority

agent = CustomerSupportAgent(config, use_mock_servers=True)

payload = CustomerPayload(
    customer_name="Sarah Johnson",
    email="sarah.j@company.com",
    query="I can't access my account after the recent update",
    priority=TicketPriority.HIGH,
    ticket_id="AST-2024-001",
)

result = await agent.run(payload)
print(result.payload.generated_response)
```

`use_mock_servers=True` routes all abilities to the mock implementations, so this runs without external services. The model-backed stages still need credentials.

## Configuration

`config/agent_config.yaml` defines the stages, their modes, and the abilities each one runs, along with the MCP server definitions. Adding or reordering a stage is a change to this file plus a stage implementation under `src/customer_support_agent/stages/`.

## Project structure

```
config/
  agent_config.yaml     Stage, ability and server definitions
  env.example           Environment template
src/customer_support_agent/
  core/
    agent.py            Orchestrator
    stages.py           Stage registry
    state_manager.py    State handling across stages
  stages/               One module per stage
  mcp/
    ability_router.py   Routes abilities to ATLAS or COMMON
    client.py           MCP client
    mock_servers.py     Mock implementations
  models/
    payload.py          CustomerPayload and ticket models
    state.py            Workflow state
    config.py           Config models
  observability/        Logging, metrics, monitoring
run_demo.py             Streamlit demo launcher
production_demo.py      Scripted end-to-end run
```

## Built with

Python · LangGraph · Azure OpenAI · Pydantic · Streamlit
