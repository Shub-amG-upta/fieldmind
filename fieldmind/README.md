# fieldmind

The agent. Standard library only (PyYAML reads the config), so it can be copied to a device without a scientific
Python stack. Do not add imports here.

Two rules shape everything: **the model never sees raw numbers** (L1 turns readings into facts and the prompt
carries facts), and **the model never has the last word** (the gate checks every cited fact ID and actions come only
from `data/kb/action_catalogue.json`).

## Single agent (`agent/`): the baseline

| File | Stage |
|---|---|
| `l0_ingest.py` | Rolling 60-minute window of sensor readings. |
| `l1_checks.py`, `l1_symbolize.py` | Limit, rate, balance, validity and pattern checks turn readings into Facts, then an evidence packet and signature. |
| `l2_triage.py` | Decides whether the model runs at all on this tick. |
| `l3_retrieve.py` | Signature match against the case library and note search, within a context budget. |
| `l4_diagnose.py`, `l5_verify.py` | Diagnostician and verifier model calls. |
| `l6_gate.py` | Citation check, action catalogue, escalation. |
| `l7_memory.py` | Promotion gate for the experience store. |
| `world_model.py` | Log-odds belief over causes. |
| `orchestrator.py` | One tick start to finish, with the degradation ladder. |
| `prompts/` | Prompt templates (boiler, Cranfield, TEP). |

Every multi-agent number is compared against this agent. Its behaviour is not changed by multi-agent work.

## Multi-agent system (`multi/`)

| File | Role |
|---|---|
| `blackboard.py` | Shared sections, each with exactly one writer (enforced in code), with staleness checks. |
| `jobs.py` | Job and result envelope (evidence tick, lane, queue wait, tokens, latency). |
| `scheduler.py` | Priorities, lane choice, one queued job per agent and side. |
| `lanes.py` | NPU lane and CPU lane, one call in flight each, HTTP to `llama-server`. |
| `agents/` | Sensor, triage, retriever, diagnostician, verifier, text reader, decider, bev, gate. |
| `merge_rules.py` | How far a model answer may move the belief (`model`, `hybrid`, `nudge`, `tiebreak`, `belief_only`). |
| `grammar.py`, `compact.py` | Answer grammars and compact prompts. |
| `orchestrator.py`, `realtime.py` | Tick loop in lockstep and real-time modes. |
| `prompts/` | One template per model agent (boiler, Cranfield, TEP). |

The hard path (sensor, retrieval and belief, scheduler, gate) publishes an assessment every tick without waiting for a
model. Model answers never write belief directly: they pass the gate, then move log-odds by a capped amount.

## Other

- `runtime/llm_backend.py`: the only file that knows how a model is invoked (`mock`, `gemini`, `litert`,
  `llamaserver` for the board lanes). Every backend fills `latency_ms`, `backend`, `model` and `tokens` on its reply.
- `assets/`: plant models for the boiler, Cranfield and TEP.
- `kb/stores.py`: asset model, case library, notes and experience store.
- `schemas.py`: Fact, WorldModel, AgentEnvelope, Assessment.
