# Tool-call robustness (GLM backend)

The GLM endpoint sometimes truncates streaming tool calls and misreports them
as complete, which surfaces as "tool call could not be parsed". Keep tool args
small to stay under the failure ceiling:

- Never emit Bash commands with inline heredocs longer than ~40 lines. Write
  the script to a file with the Write tool first, then run it.
- One tool call per message when emitting large arguments; do not batch a long
  Bash call with other long calls in the same turn.
- Prefer `Write` for any content over ~50 lines; prefer short parameter values
  everywhere else.
