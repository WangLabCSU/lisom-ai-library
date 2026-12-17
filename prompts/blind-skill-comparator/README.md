# Blind Skill Comparator

An independently usable evaluation-agent prompt. It compares output A with
output B without receiving skill identities, which reduces preference for a
familiar implementation.

## Use

1. Copy only sanitized task outputs into an evaluation directory. Remove skill
   names, implementation paths, and other identity clues from filenames and
   content where possible.
2. Read `AGENT.md` and provide `output_a_path`, `output_b_path`, `eval_prompt`,
   an optional `expectations` list, and a `comparison_result_path`.
3. Run it in a fresh agent context that has no skill-to-output mapping. Grant
   read access only to the two outputs and write access only to the result path.
4. Validate that the result is JSON and that `winner` is `A`, `B`, or `TIE`.

The module is a prompt, not an automatic benchmark runner. It requires a model
runtime with file access. It does not execute either skill or contact external
services itself.

## License and provenance

Imported from ShixiangWang/wisp-science at commit
`96f7c671a22e20b5407c481175c371c5c503ee7e`, path
`skills/skill-creator/agents/comparator.md`, with only packaging and path-boundary
clarifications. Distributed under AGPL-3.0; the upstream license text is included
as `LICENSE`. Preserve attribution and license obligations when redistributing
modified versions.
