# R NEWS Workflow Template

This is a **review-only template**, not an installed or automatically executed
GitHub Actions workflow. It adapts the SigBridgeR tag workflow to avoid
hard-coded branches, model names, and automatic pushes.

## Before use

- Copy `workflow.yml` into a target repository's `.github/workflows/` directory
  only after review and explicit maintainer approval.
- Install the sibling `r-news-changelog` prompt as
  `.github/prompts/news-changelog.md` in that repository.
- Configure a least-privilege repository secret named `NEWS_MODEL_API_KEY`.
  Never commit a token or echo it into logs.
- Confirm the API endpoint, model name, request schema, and data-handling policy
  with the model provider. The template's endpoint and model are placeholders.
- Permit the workflow to read repository contents only. It creates an artifact;
  it does not commit or push changes.

## Behavior

On a `v*.*.*` tag, the workflow collects the previous-tag-to-current-tag commit
and diff evidence, fills the prompt, calls the configured model, and uploads the
proposed changelog as an artifact. A maintainer must inspect the proposal,
compare it with the evidence, and merge a normal pull request. No release is
modified automatically.

## Safety boundaries

The workflow sends commit metadata and diff statistics to an external API. Do not
enable it where that metadata is confidential or where provider use is not
approved. The request excludes source file contents, but commit subjects can
still contain sensitive information. Third-party actions are pinned to reviewed
commit SHAs; re-review those pins before production use. `workflow.yml` is a
template: the library installer copies it as an inert file and never enables it.

## License and provenance

Adapted from WangLabCSU/SigBridgeR at commit
`f3812710c983269fd54e668e1bc3b51c8bebcfaf`, path
`.github/workflows/AI_updates_NEWS.yml`. Distributed under GPL-3.0; the upstream
license text is included as `LICENSE`.
