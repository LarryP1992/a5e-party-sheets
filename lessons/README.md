# Lessons

Study notes written after each stretch of work on this project, like the
handouts of an online course. Each lesson covers what was built, the concepts
behind it, the mistakes made along the way and how they were fixed, and a
short self-check quiz.

Lessons are numbered in the order they happened. Every lesson ends with
"Next up" so the series reads as one course.

| # | Lesson | Covers |
|---|--------|--------|
| 01 | [Your first SvelteKit page](01-first-sveltekit-page.md) | pnpm and corepack, git branches, scaffolding with `sv`, the dev server, file-based routing, `+page.svelte` and `+layout.svelte`, HTML basics, TypeScript arrays/objects/types, `src/lib` and imports, `+page.server.ts` and `load`, `$props()`, `{#each}` |
| 02 | [Components, state and a first wizard](02-components-state-and-a-wizard.md) | branch protection and pull requests, query strings, your own components and props, `{#if}`, `<nav>`, scoped CSS, `$state`, `onclick`, array indexes, `bind:group`, `<fieldset>`/`<legend>`, how long state lives |
| 03 | [Derived values and progressive disclosure](03-derived-values-and-progressive-disclosure.md) | `$derived` and formula fields, checkboxes and `bind:checked`, Booleans, `&&` and `!==`, falsy and truthy values, progressive disclosure with nested `{#if}`, hidden vs cleared state |
| 04 | [Filtered lists and a checklist hub](04-filtered-lists-and-a-checklist-hub.md) | arrays of objects in `$derived`, `!` (not), arrow functions with a parameter and implicit return, `.filter()` and `.length` (SOQL `WHERE` and `COUNT()`), one `$state` for the open card, the `class:` directive, how scoped CSS works, bugs no tool catches, comparing variants A, B and C |
| 05 | [Finding, adding and rolling back list items](05-find-push-and-roll-back.md) | numbers, objects that hold lists, `.find()` and `undefined`, narrowing, `?.` (optional chaining), TypeError and the 500 page, typed empty lists in `$state`, the ternary, `>`/`>=`/`<=`, named functions, `.push()`, `onclick={fn}` vs `fn()`, number inputs, boolean attributes, `<details>`/`<summary>`, `<section>` and the heading outline, field errors, `const`, references and deep reactivity, `if / else`, replacing a list with `.filter()`, `git diff -w` |
| 06 | [Form actions and a server-side store](06-form-actions-and-a-server-store.md) | where code runs, server-only modules, module-level state (vs Apex statics), private data behind exported functions, HTML forms and what they send, hidden inputs, `type="button"`, form actions and named actions, `async`/`await`, `satisfies`, `request.formData()`, `null`, `Number()` and `NaN`, `Number.isInteger()`, `\|\|`, `fail()` and the `form` prop, status codes 400 and 409, `load` re-running, the stale-page check, resubmission, `use:enhance` and its callback, progressive enhancement, `min`/`max` and the browser's own check, `.includes()` |
