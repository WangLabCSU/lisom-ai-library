# R NEWS Changelog Prompt

Reusable prompt for turning git evidence into an English R package changelog.
It has no executable dependencies and does not inspect repositories, call a
model, or edit files by itself.

## Use

1. Read `prompt.md`.
2. Replace `{{PACKAGE}}`, `{{VERSION}}`, `{{COMMITS}}`, `{{CHANGED_FILES}}`, and
   `{{DIFF_STAT}}` with evidence from the target package. Do not leave a
   placeholder unresolved.
3. Send the completed text to the model as a user prompt.
4. Review the returned Markdown before inserting it into `NEWS.md`.

Collect evidence with `git log`, `git diff --name-status`, and `git diff --stat`
for the previous tag through the release tag. The prompt is intentionally
model-neutral; no API key or network access is required by this module.

## License and provenance

Imported from WangLabCSU/SigBridgeR at commit
`f3812710c983269fd54e668e1bc3b51c8bebcfaf`, path
`.github/prompts/news-changelog.md`. Distributed under GPL-3.0; the upstream
license text is included as `LICENSE`.
