# Lesson 02: Components, state and a first wizard

**Dates:** 2026-12-12
**Project context:** Ticket 12, *Character creation and level-up flow prototype*, stages 4 and 5
**Branch:** `prototype/creation-flow` (throwaway; never merged into `main`)

## What you'll be able to do after this lesson

- Get a change onto a **protected `main`** through a branch and a **pull request**.
- Read values from the URL's **query string** in `load`.
- Split a page into your own **components** and pass data in with **props**.
- Choose what to show with **`{#if}`** blocks.
- Style a piece of the page with scoped **CSS**, and spot why CSS "does nothing".
- Use **`$state`** for values that change while the page is open.
- Handle clicks with **`onclick`**, and bind radio buttons with **`bind:group`**.
- Explain **how long state lives** and why that matters for the real site.

## The big picture

The prototype now has three versions of the creation flow on one page. The
URL decides which one you see, and Variant A is a working one-step-per-screen
wizard.

```
/prototypes/creation?variant=A
        │
        ▼
+page.server.ts   load({ url }) reads ?variant=  → { heritages, characterClasses, variant }
        │
        ▼
+page.svelte      {#if data.variant === 'A'} → <VariantA heritages=... characterClasses=... />
                  {:else if 'B'}             → <VariantB ... />
                  {:else}                    → <VariantC ... />
                  <nav class="switcher"> links to ?variant=A / B / C
        │
        ▼
VariantA.svelte   $state: step, heritageId, characterClassId
                  shows steps[step]; Previous / Next change `step`
```

---

## Part 1: Getting a change onto a protected `main`

Lessons live on `main` because the prototype branch is never merged. When
you pushed lesson 01 straight to `main`, GitHub refused. The repo has
**branch protection**: a rule that blocks direct pushes, so every change to
`main` arrives through a **pull request (PR)**, a proposal to merge one
branch into another that you review and then merge on GitHub.

The commit had already been made on your local `main`, so it had to be moved:

```sh
git switch -c docs/lessons-01                  # new branch here: it already holds the commit
git commit --amend -m "Add lessons folder ..."  # optional: reword the last commit (only before pushing)
git branch -f main origin/main                  # move the local `main` label back to GitHub's main
git push -u origin docs/lessons-01              # -u links the branch to GitHub for future pushes
gh pr create --fill                             # open the PR, using the commit message as its text
```

**A branch is only a label pointing at a commit.** `git branch -f` moves the
label and leaves your files alone.

**Habit:** anything meant for `main` starts on a new branch *before* you
commit:

```sh
git switch main && git pull && git switch -c docs/<name>
```

---

## Part 2: Variants and the switcher (stage 4)

### The query string

The part of a URL after `?` is the **query string**: named values the page
can read. `?variant=B` sets `variant` to `B`.

```ts
export const load: PageServerLoad = ({ url }) => {
  const variant = url.searchParams.get('variant') ?? 'A';
  return { heritages, characterClasses, variant };
};
```

- `({ url })` **destructures** the input: SvelteKit hands `load` an object
  full of request details, and this picks out `url`.
- `searchParams.get('variant')` returns the value, or `null` if there isn't
  one.
- `??` means "use the right side if the left is missing", like `BLANKVALUE()`
  in a Salesforce formula.
- **Name things for what they hold.** It holds one value, so it's `variant`,
  not `variants`.

### Your own components

A file **without** a `+` in a route folder isn't a URL. It's a piece of the
page. You import it and use it like an HTML tag. A capital first letter is how
Svelte tells `<VariantA>` (yours) from `<p>` (HTML):

```svelte
<script lang="ts">
  import VariantA from './VariantA.svelte';
</script>

<VariantA heritages={data.heritages} characterClasses={data.characterClasses} />
```

### Props: the part that was confusing

Once the step list moved into `VariantA.svelte`, the words `heritages` and
`characterClasses` meant nothing there. **Each component is sealed off.** It
can't see the page's variables. The page has to hand data in, and the
component has to declare what it expects. Those inputs are **props**.

It's an Apex method with parameters:

| Apex | Svelte |
|------|--------|
| A method: `void showOptions(List<Heritage> heritages)` | A component: `VariantA.svelte` |
| Its parameters | `let { heritages }: { heritages: Heritage[] } = $props();` |
| A call: `showOptions(myHeritages);` | `<VariantA heritages={data.heritages} />` |

Reading the props line:

| Piece | Meaning |
|-------|---------|
| `let { heritages, characterClasses }` | The props I want, as variables (destructuring) |
| `: { heritages: Heritage[]; characterClasses: CharacterClass[] }` | Their types: commas between names, semicolons between types |
| `= $props()` | Take them from whatever the parent handed me |

Your own types have to be **exported** from `stub-content.ts` and
**imported** where they're used:

```ts
import type { Heritage, CharacterClass } from '#lib/stub-content.ts';
```

### `{#if}` blocks

```svelte
{#if data.variant === 'A'}
  <VariantA ... />
{:else if data.variant === 'B'}
  <VariantB ... />
{:else}
  <VariantC ... />
{/if}
```

Always use `===` (**strict equal**, Apex's `==`). JavaScript's `==` has odd
conversion rules.

### The switcher bar

```svelte
<nav class="switcher">
  Variant: {data.variant}
  <a href="?variant=A">A</a>
  <a href="?variant=B">B</a>
  <a href="?variant=C">C</a>
</nav>
```

- `<nav>` is the tag for a group of navigation links. It's a plain box that
  also tells screen readers "this is navigation".
- Text and `{values}` can sit side by side.
- Each `href` is fixed text. Starting with `?` keeps the page and changes
  only the query string.

### Scoped CSS

A `<style>` block styles only its own component. `.switcher` targets
elements with `class="switcher"`, and `.switcher a` targets links inside one.

```css
.switcher {
  position: fixed;               /* pinned to the screen, not the page */
  bottom: 1rem;                  /* 1rem ≈ one line of text */
  left: 50%;
  transform: translateX(-50%);   /* with left: 50%, centres the bar */
  border-radius: 999px;          /* pill shape */
}
```

### Mistake 1: CSS that silently did nothing

You wrote `tanslateX`. **CSS ignores any line it doesn't understand, with no
error.** The bar still appeared, but its left edge sat at the screen's middle
instead of its centre. **Habit:** when CSS "does nothing", look for a typo
first.

### Mistake 2: an import the page didn't need

`+page.svelte` imported `heritages` and `characterClasses` straight from
`stub-content.ts`, though it only ever used `data`. That's untidy, and it
matters more than it looks: **anything a `.svelte` page imports is sent to
the browser.** Real data must come through `load` (server side), never
through a direct import.

---

## Part 3: Variant A becomes a wizard (stage 5)

A **wizard** is a multi-step form, one step per screen, with Back and Next,
like a Salesforce Screen Flow.

### `$state`: a value the screen follows

```svelte
<script lang="ts">
  let step = $state(0);
</script>

<h3>Step {step + 1} of {steps.length}: {steps[step]}</h3>
<button onclick={() => step--} disabled={step === 0}>Previous</button>
<button onclick={() => step++} disabled={step === steps.length - 1}>Next</button>
```

- `$state(0)` makes a variable starting at `0`. **Whenever it changes, every
  place that shows it redraws.** LWC fields work the same way.
- `onclick={() => step++}` hands the button a function to run *on each
  click*. `onclick={step++}` would run once, immediately.
- `disabled={...}` greys the button out while the condition is true.
- **Array positions start at 0**, as in Apex lists, so the last position is
  `steps.length - 1` and people-friendly numbering is `step + 1`.

### Radio buttons and `bind:group`

```svelte
<fieldset>
  <legend>Heritage</legend>
  {#each heritages as heritage (heritage.id)}
    <label>
      <input type="radio" name="heritage" value={heritage.id} bind:group={heritageId} />
      {heritage.name}
    </label>
  {/each}
</fieldset>
```

- Radios sharing a `name` form one pick-one-of-several group.
- `<label>` around an input makes the text clickable and tells screen readers
  what the button is for.
- **`bind:group` is two-way binding:** clicking writes the radio's `value`
  into `heritageId`, and changing `heritageId` ticks the matching radio. It's
  like Visualforce's `<apex:inputField value="{!acc.Name}">`.
- **`<fieldset>` and `<legend>`** group related inputs under a caption that
  screen readers announce. Use them instead of a `<p>` around a radio group.
- `{heritageId || '-'}` shows a dash while nothing is picked. `||` means
  "the left, unless it's empty".

### Mistake 3: a step listed twice

`"Culture"` appeared twice in `steps`, so the wizard said "of 9". **The
state display caught it.** That's why prototypes always show their state on
screen.

### The three experiments: how long does state live?

| What you did | What happened | Why |
|--------------|---------------|-----|
| Picked, then Next, then Back | Pick kept | `heritageId` belongs to the VariantA component, and VariantA stayed on screen. Only the `{#if}` inside it changed. |
| Reloaded the page | Picks lost | `$state` lives in the tab's memory. A reload starts the page fresh. |
| Switched to B and back | Picks lost | The page's `{#if}` **removed** VariantA, and its state went with it, like an Apex method's local variables when it returns. Switching back built a new one. |

**The rule: state lives as long as the thing that holds it.**

- Component state dies with its component.
- Browser state dies with the tab.
- Server state survives both.

**The design finding (recorded on ticket 12):** phone browsers quietly
discard background tabs, so a creation flow holding picks only in the
browser would lose them at the table. The real flow should **save each step
to the server as the player goes**, not only on a final Finish. Stage 9
shows how, with form actions.

---

## Key takeaways

1. **Protected `main` means branch → push → PR → merge.** Branch before you
   commit.
2. **Query strings carry page options**, read in `load` with
   `url.searchParams.get(...)`.
3. **Components are sealed off.** Data goes in through props, like method
   parameters.
4. **Data reaches pages through `load`**, never by importing it into a
   `.svelte` file.
5. **CSS fails silently.** Check spelling first.
6. **`$state` redraws the screen when it changes. `bind:` keeps an input and
   a variable in step.**
7. **State lives as long as its holder.** Anything a player must not lose
   belongs on the server.

---

## Check yourself

1. You committed to `main` locally, and the push is refused. Which three
   commands get the commit into a PR and put your local `main` back where
   GitHub's is?
2. What does `url.searchParams.get('variant') ?? 'A'` give for
   `/prototypes/creation` with no query string?
3. VariantB's markup uses `heritages`, but you forgot the `$props()` line.
   What goes wrong, and why?
4. Why shouldn't `+page.svelte` import data straight from a file in
   `src/lib`?
5. What's the difference between `onclick={() => step++}` and
   `onclick={step++}`?
6. For a 5-item `steps` array, what condition disables Next on the last
   step?
7. Which survives a page reload: a `$state` variable, or a value saved by the
   server?
8. Your `transform` line seems to be ignored. What do you check first?

<details>
<summary>Answers</summary>

1. `git switch -c <branch>` (the new branch holds the commit),
   `git branch -f main origin/main`, then `git push -u origin <branch>` and
   open the PR (`gh pr create --fill`).
2. `'A'`. `get` returns `null`, so `??` falls back to the right side.
3. `heritages` is undefined in that component, so the editor flags it and the
   page errors. Each component is sealed off and sees only what it declares as
   props.
4. Anything a `.svelte` page imports is sent to the browser. Data should come
   through `load`, which runs on the server, where access can be checked and
   the database reached.
5. The first hands the button a function to run on each click. The second
   runs `step++` once, while the page is being drawn.
6. `step === steps.length - 1`, which is `step === 4`.
7. The server-saved value. `$state` lives only in the tab's memory.
8. Spelling. CSS silently ignores what it doesn't understand (`tanslateX`).

</details>

---

## Glossary

| Term | Meaning |
|------|---------|
| **Branch protection** | A GitHub rule that blocks direct pushes to a branch, usually `main` |
| **Pull request (PR)** | A proposal to merge one branch into another, reviewed and merged on GitHub |
| **Amend** | Rewrite the most recent commit (safe only before it's pushed) |
| **Query string** | The `?name=value` part of a URL |
| **Props** | A component's inputs, handed in by its parent like method parameters |
| **`{#if}` / `{:else if}` / `{:else}`** | Show different markup depending on a condition |
| **Strict equal (`===`, `!==`)** | Compare without type conversion |
| **`<nav>`** | The HTML tag for a group of navigation links |
| **Scoped CSS** | Styles in a component's `<style>` that apply to that component only |
| **Class selector (`.name`)** | CSS that targets elements with `class="name"` |
| **Wizard** | A multi-step form, one step per screen |
| **State / `$state`** | A value that changes while the page is open, which the screen follows |
| **Event handler (`onclick`)** | A function run when something happens, such as a click |
| **Index** | A position in an array, counted from 0 |
| **Two-way binding (`bind:`)** | Keeps an input and a variable in step, both ways |
| **`<fieldset>` / `<legend>`** | A group of related inputs and its caption |
| **State lifetime** | How long a value lasts: its component, the tab, or the server |

---

## Safe to hand off to AI next time

Moving a stray commit off `main` onto a branch, opening a PR with
`gh pr create`, and scaffolding empty component files with a typed props line.

## Next up: Lesson 03

Stage 6, Variant B: one long page with **progressive disclosure**,
**`$derived`** values (a formula field for your UI), checkboxes with
**`bind:checked`**, and combining conditions with `&&`. Then stage 7,
Variant C, the **checklist hub**.
