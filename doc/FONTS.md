# What is this?

This document describes how fonts are served in this application, and how you
can add other fonts from [Google Fonts](https://fonts.google.com/).

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [How fonts are served](#how-fonts-are-served)
  * [Add another Google font](#add-another-google-font)
  * [Add weights and italics](#add-weights-and-italics)
  * [Remove a font](#remove-a-font)
  * [Load a font from Google servers](#load-a-font-from-google-servers)

## How fonts are served [ᐞ](#table-of-contents)

<a id="how-fonts-are-served"></a>

Fonts are part of the application, so browsers of the users do not contact
Google. They come from [Fontsource](https://fontsource.org/) packages, which
have the fonts of Google Fonts as npm packages:

| Font | Package | Used for |
| --- | --- | --- |
| Roboto | `@fontsource/roboto` | All texts, weights 300, 400 and 500 |
| Material Icons | `@fontsource/material-icons` | `<mat-icon>` component |

`src/styles/fonts.scss` loads the fonts, and `src/styles/variables.scss` defines
which fonts are used. The build adds a content hash to names of the font files,
so browsers can keep them for a year. Browsers download only those weights and
character sets that a page needs.

## Add another Google font [ᐞ](#table-of-contents)

<a id="add-another-google-font"></a>

This example changes the font of all texts to Open Sans.

1. Search the font from [Fontsource](https://fontsource.org/) and check its
   license. Name of the package is usually `@fontsource/` and name of the font
   in lowercase with dashes.

2. Add the package in the development container. Open a shell with `make bash`,
   and run there:

   ```bash
   yarn add --exact @fontsource/open-sans
   ```

3. Load the weights that you need in `src/styles/fonts.scss`. Each `@use` needs
   its own name after `as`:

   ```scss
   @use '@fontsource/open-sans/300' as open-sans-300;
   @use '@fontsource/open-sans/400' as open-sans-400;
   @use '@fontsource/open-sans/500' as open-sans-500;
   ```

4. Use the font in `src/styles/variables.scss`. To use it only in some places,
   add a new variable instead of changing this one:

   ```scss
   $font-family: 'Open Sans', 'Helvetica Neue', sans-serif;
   ```

5. Check the result in a browser. Network tab of the developer tools shows which
   font files are loaded, and all of them should come from your own address.

The security policy of the production image does not need any changes. Other
developers get the new package when they start the application with
`make start`.

## Add weights and italics [ᐞ](#table-of-contents)

<a id="add-weights-and-italics"></a>

Browsers imitate bold and italic texts if the right file is not loaded. Add a
line to `src/styles/fonts.scss` to use the real ones, for example:

```scss
@use '@fontsource/roboto/700' as roboto-700;
@use '@fontsource/roboto/400-italic' as roboto-400-italic;
```

## Remove a font [ᐞ](#table-of-contents)

<a id="remove-a-font"></a>

Remove its lines from `src/styles/fonts.scss`, check that nothing uses it in
`src/styles/variables.scss`, and remove the package in the shell that
`make bash` opens:

```bash
yarn remove @fontsource/open-sans
```

## Load a font from Google servers [ᐞ](#table-of-contents)

<a id="load-a-font-from-google-servers"></a>

Use this only if the font is not in Fontsource. Browsers of the users then
contact Google, which can matter for privacy, and the production build needs a
network connection.

1. Copy the `<link>` element of the stylesheet from Google Fonts to the
   `<head>` of `src/index.html`, for example:

   ```html
   <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400&display=swap" rel="stylesheet" />
   ```

2. Allow the font files in `docker/nginx.conf`, or the production image blocks
   them. Add the address to `font-src`:

   ```text
   font-src 'self' https://fonts.gstatic.com;
   ```

   The stylesheet does not need this, because the production build copies it to
   `index.html`.

3. Use the font in `src/styles/variables.scss`, and test the production image.
   Blocked fonts are not visible with `make start`.

The browser test in `e2e/navigation.spec.ts` fails if the application contacts
other servers, so allow the addresses `fonts.googleapis.com` and
`fonts.gstatic.com` there.

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
