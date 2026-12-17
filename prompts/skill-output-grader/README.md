# Skill Output Grader

An independently usable evaluation-agent prompt for checking whether a skill run
genuinely satisfies explicit expectations. It reviews both the transcript and
output artifacts and can flag weak assertions.

## Use

1. Prepare a transcript and an output directory. Optional sibling files are
   `user_notes.md`, `metrics.json`, and `timing.json`.
2. Read `AGENT.md` and provide `expectations`, `transcript_path`, and
   `outputs_dir`.
3. Grant read access to those inputs and write access only to the parent of
   `outputs_dir`, where the agent writes `grading.json`.
4. Validate the JSON schema, evidence citations, and pass/fail decisions before
   using the grade to accept a skill change.

This module does not execute a skill or contact external services. It is a prompt
for a model runtime with file access. An unverifiable expectation fails rather
than receiving partial credit.

## License and provenance

Imported from ShixiangWang/wisp-science at commit
`96f7c671a22e20b5407c481175c371c5c503ee7e`, path
`skills/skill-creator/agents/grader.md`, with only packaging and path-boundary
clarifications. Distributed under AGPL-3.0; the upstream license text is included
as `LICENSE`. Preserve attribution and license obligations when redistributing
modified versions.
