# Agent trace evaluator · Python

[![Verify](https://github.com/santoshteknur/python-agent-trace-eval/actions/workflows/verify.yml/badge.svg)](https://github.com/santoshteknur/python-agent-trace-eval/actions/workflows/verify.yml)

An agent got approval to send one notification. A retry sends it again. The final answer looks fine, but the trace reveals a second execution.

## Try it with Python 3.11+

```sh
python trace_eval.py
python -m unittest -v trace_eval
```

The first command deliberately reports **duplicate_execution** on line 4 and exits with 1. The second runs the tests. No packages or cloud account are needed.

Save the following as **example.jsonl** and run `python trace_eval.py example.jsonl` for a passing trace.

```jsonl
{"id":"A","event":"request","tool":"send"}
{"id":"A","event":"approve","tool":"send"}
{"id":"A","event":"execute","tool":"send"}
```

## What the evaluator checks

Each ID represents one proposed action. Its tool must remain the same. The permitted sequences are request → approve → execute and request → reject. Independent IDs can interleave. Invalid events leave the last valid state unchanged. Unfinished requests at end of input count as violations.

Use **-** to read from stdin. Exit codes are 0 for a clean trace, 1 for violations and 2 for command or file errors. The report includes request IDs, so use synthetic or redacted data.

[The evaluator](trace_eval.py) checks recorded order. It cannot authenticate reviewers, detect changes to tool arguments or prevent a live action.

[Explore agent token limits in C#](https://github.com/santoshteknur/dotnet-agent-budget)
