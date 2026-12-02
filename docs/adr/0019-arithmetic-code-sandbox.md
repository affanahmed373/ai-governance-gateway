# ADR 0019: Arithmetic sandbox for run_code

- Status: Accepted
- Date: 2026-12-02

## Context

`run_code` is on the spice agent's allow-list and is marked `allows_code_execution`. The gateway denied every such tool, because there was no sandbox. A container or a Python interpreter would execute attacker-supplied code. RestrictedPython and a subprocess jail are both larger than this process, and both have a history of escapes.

The tool also requires a signed approval token.

## Decision

- Accept one expression made of numbers and `+`, `-`, `*`, `/`. Walk the syntax tree in `app/sandbox.py`. Do not call `eval` or `exec`.
- Any other syntax, including names, calls, strings, and `**`, stays `code_execution_denied`.
- A safe expression still needs the approval token. `human_approved: true` is not enough.
- The result is returned with `backend: sandbox`. The model is not called.
- Division by zero returns the text `error: division by zero` and does not leave the process.

## Consequences

+ An approved `(2 + 2) * 3` returns `12` and CI fails if that call reaches OpenAI.
+ This is not a general code runner. A shop that needs real Python still has no sandbox here.
+ The expression limit is 80 characters. That blocks huge nested inputs in this process.
