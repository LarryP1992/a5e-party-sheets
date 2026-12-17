# Lesson 04: Filtered lists and a checklist hub

**Dates:** 2026-12-13 to 2026-12-17
**Project context:** Ticket 12, *Character creation and level-up flow prototype*, stage 7
**Branch:** `prototype/creation-flow` (throwaway; never merged into `main`)

## What you'll be able to do after this lesson

- Build an **array of objects inside `$derived`**, where each object has a
  field computed from state.
- Flip a Boolean with **`!`** (not).
- Write an **arrow function that takes a parameter** and returns a value.
- Narrow a list with **`.filter()`** and count it with **`.length`**, and
  relate both to SOQL `WHERE` and `COUNT()`.
- Use **one `$state` string** to track which card is open.
- Switch a CSS class on and off with the **`class:` directive**.
- Explain how **scoped CSS** works under the hood.
- Spot bugs that **no tool catches**: misspelled tags, bad CSS values, and the
  wrong binding.

## The big picture

Variant C is a **checklist hub**: every creation step is a card on one page.
You open any card, in any order, and make that step's pick inside it. Done
cards turn green, and a **Picks owed** list shows what's left.

```
/prototypes/creation?variant=C
        │
        ▼
VariantC.svelte   $state:   heritageId, placeholdersDone, characterClassId, openStep
                  $derived: steps     = one { id, name, done } per step
                            picksOwed = steps.filter(not done)

   {#each steps}                        one card per step
     card, green when done
     {#if openStep === step.id}         only the open card shows its inputs
       Close button + this step's inputs
     {:else}
       Open button
     {/if}
   {/each}

   Picks owed (count)                   the names of steps not done
   state line
```

---

## Part 1: Toy 1, a checklist that computes itself

As before, you learned the new syntax on a throwaway route,
`src/routes/toy/+page.svelte` (the page at `/toy`), and deleted it before the
stage commit.

```svelte
<script lang="ts">
  let hasTorch = $state(false);
  let door = $state("");

  let tasks = $derived([
    { id: "torch", name: "Light a torch", done: hasTorch },
    { id: "door", name: "Choose a door", done: door !== "" },
    { id: "map", name: "Find the map", done: false },
  ]);

  let tasksLeft = $derived(tasks.filter((task) => !task.done));
</script>

<!-- the torch checkbox and door radios from lesson 03 go here -->

<h2>All tasks</h2>
<ul>
  {#each tasks as task (task.id)}
    <li>{task.name}: done = {task.done}</li>
  {/each}
</ul>

<h2>Still to do ({tasksLeft.length})</h2>
<ul>
  {#each tasksLeft as task (task.id)}
    <li>{task.name}</li>
  {/each}
</ul>
```

### An array of objects inside `$derived`

You'd used both halves before: arrays of objects in the stub data, and
`$derived` in lesson 03. Here they're combined. Each object's `done` field is
computed from state, so whenever `hasTorch` or `door` changes, Svelte
**rebuilds the whole array**, and every `done` is current.

- **Salesforce parallel:** a related list where each record has a formula
  checkbox `Done__c`. Nobody ticks it; it follows the other fields.
- `done: false` is a **placeholder** step, one that can't be finished yet.
- TypeScript works out each object's type (`id`, `name`, a Boolean `done`) by
  itself, so you don't need to write a `type` for it.

### `!`: not

`!` flips a Boolean: `!true` is `false`, and `!false` is `true`. It's the same
as Apex's `!` and a formula's `NOT()`. It goes in front of what it flips:
`!task.done` reads "this task is not done".

### Arrow functions that take a parameter

Your earlier arrow functions had empty brackets: `() => step++`. A value a
function receives is a **parameter**, just as in an Apex method:

```ts
(task) => !task.done
```

Read it as "given a `task`, give back `!task.done`." With no `{ }` after the
`=>`, the function **returns** the value on the right automatically. With
braces, you'd write `return` yourself: `(task) => { return !task.done; }`.

The Apex version, as a method:

```apex
Boolean isOwed(Task task) { return !task.done; }
```

You choose the parameter's name. Name it for **one item** of the list.

### `.filter()` and `.length`

`.filter()` calls your function **once per item**, keeps the items where it
returns `true`, and hands back a **new array**. The original is unchanged.

| SOQL | Apex loop | JavaScript |
|---|---|---|
| `SELECT ... FROM Task WHERE Done = false` | `for (Task t : tasks) { if (!t.done) left.add(t); }` | `tasks.filter((task) => !task.done)` |
| `SELECT COUNT() ... WHERE Done = false` | `left.size()` | `tasksLeft.length` |

The arrow function is your `WHERE` clause. `tasksLeft` is `$derived` because
it's computed from `tasks`, which is computed from state: a formula built on
a formula.

### The experiments

| What you did | What happened | Why |
|---|---|---|
| Ticked the torch, picked a door | Both left "Still to do", and the count dropped | Their `done` became `true`, so the filter dropped them |
| Deleted the `!` | "Still to do" listed the **done** tasks | The `WHERE` clause was reversed |
| Wrote `{tasksLeft}` instead of `{tasksLeft.length}` | `[object Object],[object Object],[object Object]` | It's an array of objects. JavaScript can't guess which field to show, so it prints a placeholder for each. Markup always reaches into a field: `{task.name}` |
| Unticked the torch | "Light a torch" came back | Nothing is stored. The array is **rebuilt from scratch** on every change, so there's no stale `done: true` to clean up |

---

## Part 2: Toy 2, cards that open and close

The toy's inputs moved **inside** cards, one card per task:

```svelte
<script lang="ts">
  // hasTorch, door, tasks and tasksLeft as before, plus:
  let openTask = $state("");
</script>

<ul>
  {#each tasks as task (task.id)}
    <li class="card" class:done={task.done}>
      <strong>{task.name}</strong>
      {#if task.done}(done){/if}

      {#if openTask === task.id}
        <button onclick={() => (openTask = "")}>Close</button>
        {#if task.id === "torch"}
          <!-- the torch checkbox -->
        {:else if task.id === "door"}
          <!-- the door radios -->
        {:else}
          <p>(Not built yet)</p>
        {/if}
      {:else}
        <button onclick={() => (openTask = task.id)}>Open</button>
      {/if}
    </li>
  {/each}
</ul>

<style>
  .card {
    list-style: none;
    border: 1px solid #ccc;
    border-radius: 0.5rem;
    padding: 0.5rem 1rem;
    margin: 0.5rem 0;
  }
  .done {
    border-color: green;
    background: #eefbee;
  }
</style>
```

### One `$state` for "which card is open"

`openTask` holds the **id** of the open card, with `""` meaning "none". It's a
**picklist**, not a set of checkboxes: it holds one value, so choosing a new
one replaces the old one. If each card had its own `isOpen` Boolean, you'd
need extra code to close the others.

### Setting a variable in `onclick`

```svelte
<button onclick={() => (openTask = task.id)}>Open</button>
```

This works like `() => step++`: a function that runs on each click. The
brackets around `openTask = task.id` are optional. They say "yes, I mean to
assign here", not a mistyped `===`, and the formatter may add them for you.
Each button knows its own `task.id` because it's created inside the
`{#each}`, once per task.

### The `class:` directive

A **directive** is a Svelte instruction written like an attribute, with a
colon. You'd met `bind:`. `class:` switches one CSS class on and off:

```svelte
<li class="card" class:done={task.done}>
```

`card` is always there, and `done` is added only while `task.done` is true.
In LWC you'd usually build the class string in a getter instead.

**Accessibility:** colour alone doesn't help a player who can't see it, or
one using a screen reader. Show the word too: `{#if task.done}(done){/if}`.

### New CSS

| Property | What it does |
|---|---|
| `border: 1px solid #ccc` | A thin grey line around the box |
| `border-radius: 0.5rem` | Rounded corners |
| `padding: 0.5rem 1rem` | Space *inside* the border (top/bottom, then left/right) |
| `margin: 0.5rem 0` | Space *outside* the border, between cards |
| `list-style: none` | Hides an `<li>`'s bullet point |
| `background: #eefbee` | Fill colour |

### The experiments

| What you did | What happened | Why |
|---|---|---|
| Opened the torch card, then the door card | The torch card closed | One string holds one id: the picklist |
| Ticked the torch, closed its card | Still green, `hasTorch` still `true` | Lesson 03: **hiding is not clearing**. Here that's the point, since a player can close a card without losing the pick |
| Inspected the `<li>` while ticking | `done` came and went, and an extra class like `svelte-1abc2de` was always there | See below |
| Opened "Find the map" | Still to do didn't change | Opening isn't doing. `done` comes only from picks |

### How scoped CSS really works

Svelte gives every element in a component a made-up class (`svelte-1abc2de`)
and quietly rewrites your `.card` rule to `.card.svelte-1abc2de`. The rule
can then only match elements in that file, so styles can't leak into other
components. LWC's shadow DOM gives the same isolation. **The practical
result:** the toy's `.card` style can't reach VariantC, which needs its own
`<style>` block.

---

## Part 3: Variant C (stage 7)

### The state and the step list

```ts
let heritageId = $state("");
let placeholdersDone = $state(false);
let characterClassId = $state("");
let openStep = $state("");

let steps = $derived([
  { id: "heritage", name: "Heritage", done: heritageId !== "" },
  { id: "culture-background-destiny", name: "Culture, Background & Destiny", done: placeholdersDone },
  { id: "character-class", name: "Character Class", done: characterClassId !== "" },
  { id: "ability-scores", name: "Ability Scores", done: false },
  { id: "equipment", name: "Equipment", done: false },
  { id: "name-and-details", name: "Name and Details", done: false },
]);

let picksOwed = $derived(steps.filter((step) => !step.done));
```

- The state is the same as B's, plus `openStep`, so the variants read alike.
- Ids are lowercase with hyphens: ids for code, names for people.
- **The cards aren't gated.** B nested its `{#if}` blocks so each step waited
  for the one before. C shows every card at once on purpose, so any card can
  be opened first.

The cards follow Toy 2's pattern exactly, with B's heritage radios, the
placeholder checkbox and the class radios inside the open card.

### Mistakes: three bugs no tool caught

The type checker (`svelte-check`, the same checks behind the editor's red
underlines) reported **0 errors and 0 warnings**, but three things were
broken. **The type checker checks types. It doesn't check HTML tag names, CSS
values, or which binding suits which input.** Only looking at the screen
catches those.

| Bug | What it did | Fix |
|---|---|---|
| `<input type="checkbox" bind:group={placeholdersDone} />` | Lesson 03's Mistake 1 again: on a checkbox, `bind:group` expects an **array** from a set of boxes | `bind:checked` for one yes/no box |
| `<filedset>` | Browsers accept tags they don't know and treat them as a plain, meaningless box: no border, and no grouping for screen readers | `<fieldset>` |
| `border-radius: 0, 5rem;` | A comma for a decimal point. CSS skips lines it can't read, so the corners stayed square | `0.5rem` |

There was also a **leftover**: `readyForScores`, copied from B. C gates
nothing, so nothing used it. Copied code brings along things that only made
sense where it came from. Check each copied line still has a job.

**Habit:** after any change, look at the screen, not only the editor. HTML
and CSS fail silently, like lesson 02's `tanslateX`.

### The experiments and findings

These are recorded on ticket 12 (2026-12-17).

1. **Order.** Class-before-heritage worked, and that's fine for A5E: players
   may pick a class first (not always advised, but allowed). Creation steps
   don't constrain each other, with one exception. A **level-1 Archetype**
   depends on the class, so changing the class must re-check the archetype.
   That's stage 6's rule: re-check later picks when an earlier one changes.
2. **Picks owed** repeats what the green cards already show, so it can come
   off the creation screen. It's still a level-up rule from ticket 08, so
   stage 8 decides whether it needs its own list there.
3. **Collapsible sections, not an accordion.** You'd like several cards open
   at once, so a player can close finished cards or keep them open for
   reference. In Salesforce terms, that's `lightning-accordion` with
   `allow-multiple-sections-open`. In code, it means a **multi-select
   picklist**: an array of open ids instead of one string. HTML also has a
   built-in element for it, `<details>`, where each section opens and closes
   on its own with no state at all. That's for the real build.
4. **Verdict: C**, once polished, with the cards in a **suggested completion
   order** that players can fill in any order.

### A, B and C side by side

| | A: wizard | B: long page | C: checklist hub |
|---|---|---|---|
| Shape | One step per screen | Everything on one page, revealed in order | One card per step, any order |
| Strength | Focus, and room for details on each option | Compare options without going back | An open card gives A's focus; closed cards give B's overview |
| Order | Fixed | Fixed (nested `{#if}`) | Free, with a suggested order |
| Your pick | Rebuilds (stage 6) | Trying out builds (stage 6) | **Overall (stage 7)** |

This answers stage 6's open question: yes, C can give A's focus with B's
overview.

---

## Key takeaways

1. **A derived array rebuilds itself.** Put computed fields such as `done`
   inside it, and they're never stale.
2. **`.filter()` is `WHERE`, `.length` is `COUNT()`.** The arrow function is
   the condition, written for one item.
3. **An arrow without braces returns its value.** With braces, write
   `return`.
4. **One string for "which one is open"** works like a picklist; several open
   at once needs an array, like a multi-select picklist.
5. **`class:name={condition}`** switches a class on and off. Pair colour with
   a word for accessibility.
6. **Scoped CSS works by adding a unique class.** Each component needs its own
   styles.
7. **No red underline doesn't mean no bug.** Misspelled tags, bad CSS values
   and the wrong binding all pass the checker. Look at the screen.

---

## Check yourself

1. What does `[1, 2, 3, 4].filter((n) => n > 2)` give? And its `.length`?
2. Rewrite `(task) => !task.done` with braces.
3. Write the SOQL that matches `steps.filter((step) => !step.done).length`.
4. Why is `tasks` a `$derived`, not a plain `let`?
5. Your page prints `[object Object],[object Object]`. What did you write, and
   what should you write instead?
6. Why can opening one card close another, with no code to close it?
7. What does `class:done={step.done}` do when `step.done` is `false`?
8. You add a `.card` style to `+page.svelte`, but cards inside
   `VariantC.svelte` don't change. Why?
9. The editor shows no red underlines, but a fieldset has no border. What do
   you check first?
10. Your designer wants several cards open at once. What has to change about
    `openStep`?

<details>
<summary>Answers</summary>

1. `[3, 4]`, and its `.length` is `2`.
2. `(task) => { return !task.done; }`
3. `SELECT COUNT() FROM Step WHERE Done = false` (or `Done__c = false` on a
   custom object).
4. Its `done` fields depend on state. A plain `let` is computed once, when the
   component is built, and would never change (lesson 03).
5. You put an array of objects straight into the markup, such as
   `{tasksLeft}`. Show a field (`{task.name}` inside an `{#each}`) or a count
   (`{tasksLeft.length}`).
6. `openStep` holds one id. Setting it to a new id replaces the old one, so
   the old card's `openStep === step.id` becomes false.
7. It leaves the `done` class off. The element keeps its other classes, such
   as `card`.
8. Scoped CSS: the rule in `+page.svelte` is rewritten to match only that
   file's elements. Put the style in `VariantC.svelte`'s own `<style>` block.
9. The spelling of the tag (`<filedset>`). Browsers accept unknown tags
   silently.
10. It must hold several ids: an array instead of one string, like a
    multi-select picklist. Or use HTML's `<details>` element, which needs no
    state at all.

</details>

---

## Glossary

| Term | Meaning |
|------|---------|
| **Checklist hub** | A page of step cards that can be opened and finished in any order |
| **Parameter** | A value a function receives, named in its brackets: `(task) => ...` |
| **Return / implicit return** | The value a function gives back. An arrow with no braces returns its right side automatically |
| **`!` (not)** | Flips a Boolean: `!true` is `false` |
| **`.filter()`** | Makes a new array of the items for which a function returns `true`, like SOQL `WHERE` |
| **`.length`** | How many items an array has, like Apex `.size()` or SOQL `COUNT()` |
| **Directive** | A Svelte instruction written like an attribute, with a colon: `bind:`, `class:` |
| **`class:` directive** | `class:name={condition}` adds the class while the condition is true |
| **Scoping class** | The made-up class (`svelte-1abc2de`) Svelte adds so a component's CSS matches only its own elements |
| **Accordion** | Collapsible sections where opening one closes the others |
| **Collapsible sections** | Sections that open and close independently |
| **`<details>` / `<summary>`** | HTML's built-in collapsible section and its always-visible heading |
| **Picks owed** | Choices a player still has to make; at level-up, a level may be confirmed with picks owed (ticket 08) |
| **Type checker (`svelte-check`)** | The tool that checks types and Svelte syntax; it doesn't check tag spelling or CSS values |
| **Unknown element** | A tag the browser doesn't recognise, accepted silently as a plain box |

---

## Safe to hand off to AI next time

Giving a list of cards a border-and-green-when-done style, renaming every
leftover name after copying a toy pattern, and deleting a toy route before a
commit.

## Next up: Lesson 05

Stage 8, the **level-up flow**: hit points (roll or average), the new class
features, the choices a level brings, a review before confirming, Picks owed
at level-up, and **roll back** with "use previous choices?".
