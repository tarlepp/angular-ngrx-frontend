---
name: update-localization
description: Change frontend translations, languages, locales, and timezones while preserving state, formatting, and API behavior.
---

# What is this?

Use this skill when changing frontend translation catalogs, supported
languages, locale formatting, or timezone behavior. Translation language,
formatting locale, and timezone are separate contracts. Follow the
[shared guidance](../shared-guidance.md), including test-first development
for behavior changes.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Localization map](#localization-map)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Localization map [ᐞ](#table-of-contents)

<a id="localization-map"></a>

Inspect the affected implementation and consumers:

* [`transloco.config.ts`](../../../transloco.config.ts),
  [`src/main.ts`](../../../src/main.ts), the
  [HTTP loader](../../../src/app/shared/Loaders/transloco-http.loader.ts), and
  the [English](../../../src/assets/i18n/en.json) and
  [Finnish](../../../src/assets/i18n/fi.json) catalogs: extraction, runtime
  configuration, catalog loading, and translations.
* [Language](../../../src/app/shared/enums/language.enum.ts) and
  [locale](../../../src/app/shared/enums/locale.enum.ts) enums,
  [available languages](../../../src/app/shared/constants/languages.constant.ts),
  [locale registration](../../../src/app/app.locales.ts), and the
  [header](../../../src/app/shared/components/header/header.component.ts):
  supported values and language selection.
* [Layout state](../../../src/app/store/layout/layout.state.ts),
  [actions](../../../src/app/store/layout/layout.actions.ts),
  [reducer](../../../src/app/store/layout/layout.reducer.ts),
  [selectors](../../../src/app/store/layout/layout.selectors.ts), and
  [effects](../../../src/app/store/layout/layout.effects.ts): localization
  state and runtime side effects.
* [Application initialization](../../../src/app/app.component.ts), the
  [session storage meta-reducer](../../../src/app/store/meta-reducers/local-storage-sync.reducer.ts),
  and [authentication effects](../../../src/app/store/authentication/authentication.effects.ts):
  rehydration, startup, and localization from authenticated user data.
* [Date](../../../src/app/shared/pipes/local-date.pipe.ts) and
  [number](../../../src/app/shared/pipes/local-number.pipe.ts) pipes and the
  [Accept-Language interceptor](../../../src/app/shared/interceptors/accept-language.interceptor.ts):
  formatting and outgoing API language.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Define the affected boundary: translated text, supported values, initial
   defaults, persistence, authentication, formatting, or API headers. Ask
   before changing preference precedence, unsupported-value behavior, or
   public language and locale contracts.
2. Keep translation keys and placeholders consistent in both `en.json` and
   `fi.json`. Use Transloco in templates and the existing marker pattern for
   extracted TypeScript or dynamic keys. Verify actual consumers and rendered
   output; a catalog entry alone does not establish that it is used.
3. When adding or removing a language or locale, inspect the enums, language
   list, Transloco runtime and extraction configuration, locale data,
   catalogs, menu labels, and consumers together. A language catalog alone does
   not register a formatting locale. Preserve existing stored values unless a
   migration and fallback policy are agreed.
4. Trace initialization and authenticated updates before changing preference
   handling. Layout state is rehydrated from session storage, and startup
   dispatches its localization. Login success also dispatches localization
   decoded from user data. Verify the intended precedence and behavior on
   reload, login, and logout rather than assuming permanent account storage.
5. Review state and effects together. The reducer normalizes language and
   locale and validates timezone changes; effects also apply action values to
   Transloco, the document language, and Luxon. Do not assume a normalized
   state value is automatically the value applied by an effect. The initial
   timezone is `UTC`, while an unsupported timezone action falls back to
   `Europe/Helsinki` in the reducer; preserve or explicitly agree to change
   these distinct behaviors.
6. For formatting, preserve stable timezone identifiers and distinguish zones
   from offsets. Check representative daylight-saving and fractional-offset
   cases when relevant. Inspect date and number pipe caching and input changes,
   as well as locale and timezone changes, when altering formatted output.
   Trace the interceptor and backend contract before changing headers; do not
   infer server-side language negotiation from frontend behavior.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

* Use [write-tests](../write-tests/SKILL.md) for affected behavior: test
  relevant state transitions, effects, rendered translations and parameters,
  request headers, persistence, and formatting at the appropriate boundary.
  Include invalid inputs, fallback, reload, and authentication paths when
  changed. Keep time-sensitive examples deterministic.
* Run project commands inside the Node development container. Inspect
  [`package.json`](../../../package.json) and
  [CI](../../workflows/main.yml) first: `yarn extract-translations` can add
  and remove catalog keys, and `yarn check-translations` modifies catalog
  files and compares them with Git. Preserve existing edits, review the
  resulting diff, and do not treat an expected uncommitted catalog diff as
  proof of missing translations. Use an isolated checkout when needed.
* For this skill's Markdown, run `yarn lint:md` and explicitly lint this new
  file with `npx markdownlint-cli2 .github/skills/update-localization/SKILL.md`;
  the repository lint command only includes tracked Markdown files.
* Report checks and any unverified runtime behavior. Static documentation
  checks do not prove that a client discovers or loads the skill.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
