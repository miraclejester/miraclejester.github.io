# agent/

`orchestrator.py` is the multi-agent pipeline that generated this site. It is committed here
as a reference copy so the build described in [section 2 of the root README](../README.md#2-how-agentic-development-built-this-site)
can be read alongside the site it produced.

**This copy does not run from this directory.** The working script lives one level above this
repository, in the `portfolio-builder` workspace, and resolves its paths relative to itself:

```python
WORKSPACE = Path(__file__).parent / "workspace"
```

From `agent/` that would resolve to `workspace/app/agent/workspace/`, which does not exist. The
script also expects the sibling content folders (`workspace/projects/`,
`workspace/professional-experience/`, `workspace/site/`) that are deliberately not part of this
repository. Treat the file as a snapshot of the version that produced the current site, not as
an entry point.

## What it does

A single `query()` call runs an orchestrator with nine subagents registered as
`AgentDefinition`s — migration, content, about, writer, data, scaffold, developer, build, and
QA. Each gets its own system prompt and restricted tool list, each runs on Sonnet, and the
orchestrator invokes them in sequence because every stage consumes the previous stage's output.
Two shared prompt blocks, `DATA_SCHEMA` and `STYLING_RULES`, are concatenated into the agent
prompts so no agent can drift from the others.

The root README covers the agents and the orchestration loop in full.

## Running it

For reference, in the `portfolio-builder` workspace:

```
pip install -r requirements.txt
# .env alongside orchestrator.py:
#   ANTHROPIC_API_KEY=...
python orchestrator.py
```

The run streams to stdout and writes a full transcript to `run.log.jsonl`.
