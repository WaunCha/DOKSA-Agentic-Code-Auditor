# Agentic Code Auditor

A code security auditor that works like a human reviewer: it finds every path from user input to a dangerous function, then an AI agent investigates each path and decides whether it is a real vulnerability or a false alarm.

## Why

Classic scanners match patterns like "`execute` was called" and flood teams with false alarms, so people stop reading the results. This project splits the job in two:

1. **Find the candidates with facts.** Joern builds a code property graph (a graph of the code that shows where every value comes from and goes) and lists every path from user input to a dangerous call.
2. **Judge them with an AI agent.** For each path, an LLM reads the code with read-only tools and returns a verdict with line numbers, so a human can check it.

Every verdict is scored against known answers, and the agent is tested against prompt injection hidden in the code it reviews.

## How it works

```
source code
   |
   v
[Stage 1] Joern: joern-parse -> code property graph -> flows.sc -> flows.json
   |        every path from a source (user input) to a sink (dangerous call)
   v
[Stage 2] LangGraph agent, one flow at a time
   |        investigate (LLM) <-> tools: read_lines, read_function, find_callers
   |        decide -> Verdict {vulnerable, vuln_class, reason, fix}
   v
[Stage 3] Evaluation
            precision / recall against labeled targets, prompt injection tests
```

- **Source**: where untrusted input enters, like `request.args.get(...)`.
- **Sink**: a dangerous call, like `cur.execute`, `os.system` or `send_file`.
- **Flow**: the path a user value takes from a source to a sink.
- **False positive**: a flow that looks dangerous but is protected on the way, so it is not a real bug.

### Design choices

- **Local model** (Ollama): the audited code never leaves the machine.
- **Read-only tools with a path guard**: the agent can only read the scanned folder. It cannot run code, change files, or read the answer keys.
- **Bounded loop**: at most 6 tool calls per flow, then it must decide.
- **Structured verdicts** (Pydantic): fixed fields that can be scored, sorted and sent to other tools.

## Project layout

```
samples/vuln_app/   target app with labeled bugs and safe look-alikes
joern/flows.sc      Joern script: exports every source-to-sink flow as JSON
auditor/            Python package
  cpg.py            runs Joern, loads and groups the flows
  run.py            CLI: extract and print the flows
  models.py         data shapes: Step, Flow, Verdict
  llm.py            the local model
  tools.py          the agent's read-only tools
  agent.py          the LangGraph loop
  triage.py         CLI: run the agent on every flow
  score.py          CLI: precision and recall
eval/               answer keys, kept out of the agent's reach
tests/              unit tests
notes/              my working notes
out/                generated files, never committed
```

## Run it

Requires Java 21+, Joern on your PATH, Python 3 and Ollama.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Stage 1: extract the flows
python -m auditor.run samples/vuln_app

# Stage 2: let the agent judge each flow, then score it
ollama pull qwen2.5:7b
python -m auditor.triage samples/vuln_app      # --verbose to watch every tool call
python -m auditor.score eval/vuln_app_labels.json

pytest -q
```

## Test target

`samples/vuln_app/app.py` is a small Flask app with 3 real bugs and 3 safe look-alikes, so results can be scored.

| Route | Label | Why |
|---|---|---|
| /user | VULN | SQL injection: the id is concatenated into the query |
| /user_safe | SAFE | Parameterized query: input never touches the SQL text |
| /ping | VULN | Command injection through the ping_host helper |
| /ping_safe | SAFE | Argument list, no shell |
| /download | VULN | Path traversal: `../` escapes the upload folder |
| /download_safe | SAFE | `basename` strips every folder from the input |

## Results

| Setup | Reported as bugs | Real bugs found | False alarms | Precision | Recall |
|---|---|---|---|---|---|
| Joern alone | 5 | 3 of 3 | 2 | 0.60 | 1.00 |
| Joern + agent | not measured yet | | | | |

Precision: of what was reported, how much was real. Recall: of the real bugs, how many were found. Joern alone catches every bug but half of its reports are false alarms. The agent's job is to raise precision without losing recall.

## Known limitations

- **Joern alone over-reports.** The flows into the 3 safe routes still appear, because Joern proves that user data reaches the call but does not understand protections like a parameterized query, an argument list with no shell, or `os.path.basename`. That is the gap the agent fills.
- **Narrow coverage so far.** Sources are Flask request objects and sinks are a fixed list of SQL, shell and file calls. Other frameworks and sink types need to be added.
- **Small test set.** Results come from a 6-route sample app. Real applications are the next test.
- **The agent can be wrong.** A small local model can misjudge a flow or be misled by the code it reads. Every verdict cites line numbers so a human can check it, and scoring catches any drop in accuracy.
