# Summary

* Describe the change
* Explain why it is needed

## Validation

* [ ] Ran the smallest relevant checks for this change
* [ ] Ran markdown lint when documentation files changed
* [ ] Updated tests when behavior changed
* [ ] Updated translations when user-facing text changed
* [ ] Updated relevant documentation when behavior, architecture, workflow, or
      contributor-facing commands changed
* [ ] For AI-assisted work, included changed paths, exact validation results,
      and skipped, blocked, or unverified checks in the handoff
* [ ] For AI-guidance changes, distinguished static checks, manual contract
      review, and live-client verification, or stated why a category did not apply

## Repository architecture checklist

* [ ] Kept Angular code aligned with standalone component architecture
* [ ] Reused existing shared patterns before introducing new ones
* [ ] Used existing NgRx patterns when shared state changed
* [ ] Updated related actions, reducers, selectors, and effects together when
      shared state changed
* [ ] Avoided unrelated refactors
* [ ] Avoided new dependencies unless they were necessary
