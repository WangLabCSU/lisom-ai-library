# Tool-call robustness (parse failures)

Tool-call parse failures can have several causes; do not assume a backend
defect. Keep arguments small as a reversible robustness measure:

- Never emit Bash commands with inline heredocs longer than ~40 lines. Write
  the script to a file with the Write tool first, then run it.
- One tool call per message when emitting large arguments; do not batch a long
  Bash call with other long calls in the same turn.
- Prefer `Write` for any content over ~50 lines; prefer short parameter values
  everywhere else.
