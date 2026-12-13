# Lesson 01: Your first SvelteKit page

**Dates:** 2026-12-04 to 2026-12-12
**Project context:** Ticket 12, *Character creation and level-up flow prototype*
**Branch:** `prototype/creation-flow` (throwaway; never merged into `main`)

## What you'll be able to do after this lesson

- Fix and use **pnpm**, and explain what a package manager is for.
- Make a **git branch** for throwaway work and **commit** to it.
- **Scaffold** a SvelteKit app and run its **dev server**.
- Explain how **file-based routing** turns a folder into a URL.
- Write a page in **HTML** with headings, links and nested lists.
- Describe data with **TypeScript types**, arrays and objects.
- Load data on the **server** with `load` and display it with `{#each}`.

## The big picture

The goal of ticket 12 is to find out what creating and levelling up a
character should *look* like, before the real site is built. A **prototype**
is throwaway code that answers one question. You don't polish it, you don't
test it, and you don't keep it on `main`. It lives on its own branch and
holds its data in memory, with no database.

Here is the page so far, and how its pieces connect:

```
Browser asks for /prototypes/creation
        │
        ▼
src/routes/prototypes/creation/+page.server.ts   ← runs on the server
    load() returns { heritages, characterClasses }
        │                       ▲
        │                       └── imported from src/lib/stub-content.ts
        ▼
src/routes/prototypes/creation/+page.svelte      ← the page
    receives it as `data`, loops over it with {#each}
        │
        ▼
src/routes/+layout.svelte wraps the page, then HTML goes to the browser
```

---

## Stage 1: Tools, branch, scaffold, run

### pnpm and corepack

A **package** is a library of code someone else wrote, such as SvelteKit
itself. A **package manager** downloads packages and records which ones your
project needs in `package.json`, a little like the dependency list in a
Salesforce `sfdx-project.json`. This project uses **pnpm**.

**Corepack** is a helper that ships with Node and installs package managers.
Its stored copy of pnpm had gone missing (`Cannot find module ... pnpm.cjs`),
so you reinstalled it:

```sh
corepack install -g pnpm@latest   # downloads pnpm 12.26.0
pnpm -v                           # prints the version: it works
```

### Branches

A **branch** is a separate line of history in git. It's like a Salesforce
sandbox: you can experiment freely, and `main` (the real project) is never
touched.

```sh
git switch main
git pull                               # bring main up to date first
git switch -c prototype/creation-flow  # -c = create the branch and move onto it
```

### Scaffolding

**Scaffolding** means generating a project's starting files from a template.
`sv` is SvelteKit's official tool, and `pnpm dlx` runs a tool once without
installing it:

```sh
pnpm dlx sv create prototype-creation-flow
# SvelteKit minimal · TypeScript · no add-ons · pnpm
```

The app went into its own subfolder for two reasons: the name makes it
obviously a prototype, and the template's `README.md` and `.gitignore` can't
overwrite the repo's real ones.

> **Version note.** This installed **SvelteKit 3.2**. The project plan says
> 2.x, so the real app will pin a version on purpose (ticket 15). One visible
> difference: in SvelteKit 3 the shortcut to `src/lib` is `#lib`. Older
> tutorials write `$lib`.

### The dev server

```sh
cd prototype-creation-flow
pnpm dev        # serves the site at http://localhost:5173
```

A **dev server** runs the site on your own machine and reloads the page every
time you save a file.

- **Ctrl + C** in its terminal stops it.
- It stops when you close the terminal or restart the Mac, so you run
  `pnpm dev` again at the start of each session.
- If an old server is still running, a new one quietly takes the next port
  (5174 and so on). An unfamiliar port number is your clue.
- To find and stop a server whose window you've lost:

  ```sh
  lsof -nP -iTCP:5173 -sTCP:LISTEN   # shows the process ID (PID)
  kill <PID>                         # politely asks it to shut down
  ```

---

## Stage 2: Routes and your first page

### File-based routing

A **route** is a URL path the site answers. In SvelteKit, **where a file sits
decides its URL**: each folder under `src/routes/` adds one piece to the path.

| File | URL |
|------|-----|
| `src/routes/+page.svelte` | `/` |
| `src/routes/prototypes/creation/+page.svelte` | `/prototypes/creation` |

- Files starting with **`+`** are the ones SvelteKit itself reads. Other files
  in a route folder don't create URLs, which makes them a good home for page
  pieces (stage 4).
- A **`.svelte` file is a component**: one self-contained piece of the UI,
  with HTML, an optional `<script>` and an optional `<style>`.
- **`+layout.svelte` wraps every page below it.** `{@render children()}` marks
  where the page goes. It's like a Lightning page template with one region.

### HTML basics

HTML describes a page's structure with **tags**: an opening tag, the content,
then a closing tag.

```html
<h1>Main heading</h1>
<p>A paragraph.</p>
<a href="/somewhere">A link</a>   <!-- href is an attribute -->
<ol>                              <!-- numbered list -->
  <li>An item</li>
</ol>
<!-- a comment: the browser doesn't show it -->
```

### Mistake 1: a file path used as a link

What you first wrote:

```svelte
<a href="src/routes/prototypes/creation/+page.svelte">
```

That's a **file path**, where the code sits on disk. An `href` needs a
**URL path**, the address the browser asks the site for. SvelteKit turns the
first into the second, and neither `src/routes` nor `+page.svelte` ever appears
in a URL. It *seemed* to work because the dev server will hand out raw source
files. A production build (the compiled site that runs on the real server)
doesn't include them, so the link would break once deployed.

The fix:

```svelte
<p><a href="/prototypes/creation">Create a new Character</a></p>
```

The leading `/` makes the path **absolute**: it starts from the site's root,
not from the current page.

**How to check:** click the link and read the address bar. It should show the
URL, not a file path.

---

## Stage 3: Stub content and `load`

Each creation step needs options to choose from. The real site will read them
from the database. The prototype uses a **stub**: hard-coded data that stands
in for the real thing.

### Arrays, objects and types

| TypeScript | Meaning | Apex parallel |
|------------|---------|---------------|
| `['Bless', 'Shield']` | **array**: an ordered list | `List<String>` |
| `{ id: 'elf', name: 'Elf' }` | **object**: named fields | an sObject record |
| `const x = ...` | a name that can't be reassigned | `final` |
| `type Heritage = { id: string; name: string }` | **type**: the shape data must have | a class with only fields |
| `Heritage[]` | an array of `Heritage` | `List<Heritage>` |
| `export` | lets other files use the name | `public` |

Your stub file, `src/lib/stub-content.ts`:

```ts
type CharacterClass = { id: string; name: string };
type Heritage = { id: string; name: string };

export const characterClasses: CharacterClass[] = [
  { id: 'berserker', name: 'Berserker' },
  { id: 'druid', name: 'Druid' },
  // ...
];
```

- **`class` is a reserved word** in JavaScript, as in Apex, so you can't name
  a variable `class`. That's why these are `CharacterClass` and
  `characterClasses`.
- **Ids are for code and names are for people.** Keep ids consistently
  lowercase (`'ranger'`, not `'Ranger'`) so comparisons and URLs never trip
  over capital letters.

### `src/lib` and imports

`src/lib/` holds shared code that isn't a page. Other files bring it in with
an **import**, and one line can import several names:

```ts
import { heritages, characterClasses } from '#lib/stub-content.ts';
```

### `+page.server.ts` and `load`

A `+page.server.ts` file runs **only on the server**, never in the browser.
That's the same arrangement as Apex on Salesforce's servers. Its `load`
function runs before the page displays, and whatever object it returns becomes
the page's `data`.

```ts
import { heritages, characterClasses } from '#lib/stub-content.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = () => {
  return { heritages, characterClasses };
};
```

- `() => { ... }` is an **arrow function**: a short way to write a function.
- `{ heritages, characterClasses }` is shorthand for
  `{ heritages: heritages, characterClasses: characterClasses }`.
- `./$types` is generated by SvelteKit. `PageServerLoad` tells the editor what
  `load` may return.

### Mistake 2: two `load` functions

You first wrote one `load` per array. A name can be declared only once in a
file, and a page has exactly **one** `load`. The fix is a single `load`
returning one object that carries both arrays (shown above). It's also worth
being clear on two words:

- **Values** are the data itself (the arrays). `load` returns values.
- **Types** only describe the shape of values. They stay in the stub file.

### Receiving data and looping

```svelte
<script lang="ts">
  import type { PageProps } from './$types';
  let { data }: PageProps = $props();
</script>

{#each data.heritages as heritage (heritage.id)}
  <li>{heritage.name}</li>
{/each}
```

- `$props()` is a **rune**, one of Svelte 5's `$` keywords. It means "the
  inputs handed to this component". For a page, `data` is what `load`
  returned. It's like an LWC `@api` property.
- `let { data } = ...` is **destructuring**: picking a named field out of an
  object.
- `{#each list as item (item.id)}` repeats its markup once per item. The
  `(item.id)` is the **key**, which tells Svelte which item is which.
- `{heritage.name}` puts a value into the HTML.

### Mistake 3: the list that wouldn't nest

You indented a `<ul>` under "Heritage", and the formatter pushed it back out
every time you saved. The cause:

```svelte
<li>Heritage</li>   <!-- this </li> already closed the item -->
  <ul>...</ul>      <!-- so this list sits outside it, however far it's indented -->
```

**In HTML, nesting comes from where the closing tag sits, not from
indentation.** The formatter re-indents to match the real structure. The fix
was to move the closing tag:

```svelte
<li>
  Heritage
  <ul>
    {#each data.heritages as heritage (heritage.id)}
      <li>{heritage.name}</li>
    {/each}
  </ul>
</li>
```

An `<ol>` may contain only `<li>` elements directly. Browsers forgive a
mistake here, but screen readers rely on the structure, and accessibility is
a launch requirement.

**Habit to keep:** when the formatter "undoes" your indentation, check where
your closing tags are.

---

## Key takeaways

1. **The folder is the URL.** `src/routes/a/b/+page.svelte` is `/a/b`.
2. **`href` takes a URL path, never a file path.** Start internal links
   with `/`.
3. **One page, one `load`, one returned object.** Add more fields to the
   object, not more functions.
4. **Server code (`+page.server.ts`) runs on the server.** The page only sees
   what `load` returns.
5. **Nesting follows closing tags.** Indentation is for people; the formatter
   reflects the truth.
6. **Commit at stable points**, and stage files by path
   (`git add prototype-creation-flow`), never `git add .` in this repo.

---

## Check yourself

Try each question before opening the answer.

1. Which URL does `src/routes/party/sheet/+page.svelte` answer?
2. Why didn't `href="src/routes/prototypes/creation/+page.svelte"` count as a
   working link?
3. What's wrong with exporting two functions named `load` from one file?
4. Where does code in `+page.server.ts` run, and what can the page see of it?
5. What does `(heritage.id)` do in an `{#each}` block?
6. You save a file and the formatter moves your `<ul>` back out of its `<li>`.
   What do you check first?
7. You run `pnpm dev` and the site appears on port 5174 instead of 5173. What
   does that tell you?

<details>
<summary>Answers</summary>

1. `/party/sheet`.
2. It's a file path. The dev server happened to serve the raw source file, but
   a production build has no source files, so the link would break once
   deployed. Links need URL paths such as `/prototypes/creation`.
3. A name can be declared only once per file, and SvelteKit expects exactly
   one `load` per page. Return one object with several fields instead.
4. Only on the server. The page sees only the object `load` returns, which
   arrives as `data`.
5. It's the **key**: it tells Svelte which item is which, so it can update the
   list correctly when it changes. LWC's `for:each` has the same idea.
6. Where the closing `</li>` is. If it closes before the `<ul>`, the list
   isn't inside the item.
7. An older dev server is still running on 5173. Stop it with Ctrl + C in its
   terminal, or with `lsof` and `kill`.

</details>

---

## Glossary

| Term | Meaning |
|------|---------|
| **Package / package manager** | A library of others' code / the tool (pnpm) that downloads and tracks packages |
| **Corepack** | Node's helper that installs package managers |
| **Branch** | A separate line of git history, like a sandbox |
| **Commit** | A saved snapshot of your work, with a message saying why |
| **Scaffold** | Generate a project's starting files from a template |
| **Dev server** | Runs the site locally and reloads on save |
| **Production build** | The compiled site that runs on the real server |
| **Route** | A URL path the site answers |
| **Component** | A self-contained piece of UI (a `.svelte` file) |
| **Layout** | A component that wraps every page below it |
| **Tag / attribute** | HTML's `<x>...</x>` markers / extra information inside an opening tag |
| **Absolute path** | A URL path starting with `/`, counted from the site's root |
| **Stub** | Hard-coded data standing in for the real source |
| **Type** | A description of the shape data must have |
| **Array / object** | An ordered list / a bundle of named fields |
| **Import / export** | Bring a name in from another file / allow other files to use it |
| **Arrow function** | The short function syntax `() => { ... }` |
| **`load`** | The function that gathers a page's data on the server |
| **Rune** | A Svelte 5 keyword starting with `$`, such as `$props()` |
| **Destructuring** | Picking named fields out of an object: `let { data } = ...` |
| **Key (in `{#each}`)** | The value that identifies each item in a list |
| **Formatter** | A tool (here probably Prettier) that rewrites code layout on save |

---

## Safe to hand off to AI next time

You've now done these once by hand, so it's reasonable to ask Claude to do
them in future: repairing pnpm with corepack, creating a branch, scaffolding a
SvelteKit app, and starting or stopping the dev server.

## Next up: Lesson 02

Stage 4: reading the **query string** (`?variant=A`), building your own
**components** (`VariantA.svelte` and the others), choosing between them with
**`{#if}`**, and a first taste of **CSS** for the switcher bar. Then stage 5,
where Variant A becomes a one-step-per-screen wizard and **`$state`** appears.
