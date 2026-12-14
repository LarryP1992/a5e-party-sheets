# Lesson 03: Derived values and progressive disclosure

**Dates:** 2026-12-12 to 2026-12-13
**Project context:** Ticket 12, *Character creation and level-up flow prototype*, stage 6
**Branch:** `prototype/creation-flow` (throwaway; never merged into `main`)

## What you'll be able to do after this lesson

- Compute values from state with **`$derived`**, and say when to use it
  instead of `$state`.
- Bind a yes/no **checkbox** to a Boolean with **`bind:checked`**.
- Combine conditions with **`&&`**, and turn "something is chosen" into a
  real Boolean with **`!==`**.
- Explain **falsy** values and why `&&` doesn't always return `true` or `false`.
- Build **progressive disclosure** with **nested `{#if}`** blocks.
- Explain why **hiding a section doesn't clear its state**, and what that
  means for the real builder.

## The big picture

Variant B shows the whole creation flow on one long page. Each section
appears only once the one above it is done.

```
/prototypes/creation?variant=B
        │
        ▼
VariantB.svelte   $state:   heritageId, placeholdersDone, characterClassId
                  $derived: readyForScores = heritage chosen && class chosen

   Heritage radios                       always shown
   {#if heritageId !== ""}
     Culture, Background, Destiny        one "Pretend these are done" checkbox
     {#if placeholdersDone}
       Class radios
       {#if readyForScores}
         Ability Scores                  (Not built yet)
       {/if}
     {/if}
   {/if}

   state line                            outside every {#if}, always visible
```

---

## Part 1: Toys first

You learned the new syntax on a throwaway route, `src/routes/toy/+page.svelte`
(so the page was at `/toy`), and deleted it before committing:

```svelte
<script lang="ts">
  let hasTorch = $state(false);
  let door = $state("");
  let canEnter = $derived(hasTorch && door !== "");
</script>

<label>
  <input type="checkbox" bind:checked={hasTorch} />
  I have a torch
</label>

<fieldset>
  <legend>Which door?</legend>
  <label><input type="radio" name="door" value="left" bind:group={door} /> Left</label>
  <label><input type="radio" name="door" value="right" bind:group={door} /> Right</label>
</fieldset>

{#if canEnter}
  <p>You step through the {door} door.</p>
{/if}

<p>hasTorch = {hasTorch} · door = {door || "-"} · canEnter = {canEnter}</p>
```

### `$derived`: a formula field for your UI

A **derived value** is computed from other values and recalculates by itself
whenever they change. You never set it yourself.

- **Salesforce parallel:** a **formula field**. Nobody types into
  `Total__c = Qty__c * Price__c`; it's always current and never really
  stored. `$state` is the input field; `$derived` is the formula.
- **ADR 0003 parallel:** "store choices, derive every number." The real site
  stores the player's *choices* and has the rules engine compute AC, HP and
  the rest. `$state` holds what was chosen; `$derived` holds what follows.
- **Rule:** if a value can be computed from state, make it `$derived`. A
  second `$state` that you keep in sync by hand will go stale the day you
  forget, just like copying a formula's result into a text field.

**Experiment: take the `$derived` away.** Written as a plain
`let canEnter = hasTorch && door !== "";`, `canEnter` is computed **once**,
when the component is built (both inputs empty, so `false`), and never again.
That's a one-time copy, not a formula.

### Checkboxes and `bind:checked`

A **checkbox** answers yes or no, so it binds to a **Boolean** (`true` or
`false`, as in Apex) with `bind:checked`. It's two-way, like `bind:group`:
ticking sets the variable, and setting the variable ticks the box. In LWC
you'd read `event.target.checked` in an `onchange` handler; the binding does
that for you.

### `&&`, `!==` and falsy values

- `a && b` is **"and"**: true only when both sides are. Same as Apex `&&`, or
  `AND()` in a formula.
- `x !== ""` is **"not equal"**, strictly. Apex writes it `!=`.
- **Falsy** values count as "nothing" in a condition: `false`, `""` (an empty
  string), `0`, `null` and `undefined`. Everything else is **truthy**. That's
  how `heritageId || "-"` shows a dash while nothing is picked.
- **The catch:** `&&` returns one of its *sides*, not always a Boolean.
  `hasTorch && door` gives back `"left"` once both are filled in. Writing
  `door !== ""` turns "something is chosen" into a real `true`/`false`.

**Experiment: drop the `!== ""`.** With `$derived(hasTorch && door)`, the state
line showed `canEnter = left` instead of `canEnter = true`.

---

## Part 2: Variant B (stage 6)

**Progressive disclosure** means showing the next part of a form only once
the part before it is done, so the player sees one thing to do at a time
while everything stays on one page.

```svelte
let heritageId = $state("");
let placeholdersDone = $state(false);
let characterClassId = $state("");
let readyForScores = $derived(heritageId !== "" && characterClassId !== "");
```

- `characterClassId` matches Variant A's name, so the variants read alike.
- One checkbox stands in for Culture, Background and Destiny, which aren't
  built yet. A **placeholder** is a cheap stand-in that lets you test the flow
  around a part you haven't made.
- The state line sits **outside** every `{#if}`, so it stays visible however
  much of the form is hidden.

### Nested `{#if}`

An `{#if}` can sit inside another. Hiding the outer one hides everything
inside it, which is exactly what progressive disclosure needs: if an earlier
section stops being done, every section below goes too. As lesson 01 showed,
the closing tags decide what's inside what, not the indentation.

### Mistake 1: `bind:group` on a checkbox

The checkbox wouldn't tick and untick properly. It had
`bind:group={placeholdersDone}`. For checkboxes, `bind:group` does a
different job: it collects the `value` of every ticked box in a *set* of
checkboxes into an **array**. The box had no `value`, and `placeholdersDone`
is a Boolean, not an array.

| Input | Binding | The variable holds |
|-------|---------|--------------------|
| Radios (pick one) | `bind:group` | the chosen `value` (a string) |
| One checkbox (yes/no) | `bind:checked` | `true` / `false` |
| Several checkboxes (pick any) | `bind:group` | an array of the ticked values |

A single checkbox doesn't need a `name` either. Names group radios, and later
they label the values a form submits.

### Mistake 2: a dash that hid a real answer

`{placeholdersDone || "-"}` showed `-` when the value was `false`, because
`false` is falsy. The dash is for "nothing chosen yet" (an empty string). For
a Boolean, `false` *is* an answer: show it as it is.

### Mistake 3: `{#if}` blocks side by side

The first version put the four `{#if}` blocks one after another instead of
inside each other. After picking a class and then unticking the box, Class
disappeared but **Ability Scores stayed on screen**: `readyForScores` only
checks heritage and class, and both were still set. A player would see step
4 with no step 3 above it. Nesting the blocks fixed it.

### The experiments: hiding is not clearing

| What you did | What happened | Why |
|--------------|---------------|-----|
| Picked a class, then unticked the box | Class section hidden, `characterClassId` kept | The variable lives in VariantB's `<script>`, so it belongs to the component, not the fieldset. `{#if}` only adds and removes *markup*. |
| Ticked the box again | The class radio was already selected | Same variable, still holding the pick |
| Changed heritage after picking a class | Class pick kept, unchecked | Nothing re-checks later picks when an earlier one changes |

This is lesson 02's rule again: **state lives as long as its holder.** In
stage 5 switching variants removed the whole component, so its state went
with it. Here only a fieldset went away, and the holder, VariantB, stayed.

**The design finding (recorded on ticket 12):** keeping picks is kind, since a
player who goes back doesn't redo everything. But a hidden pick is still in
the data, and a new heritage could make a later pick illegal. The real
builder should **re-check every later pick when an earlier step changes**
(`evaluate`, ADR 0005), and show any pick that's now illegal as unselected,
with its reason, as ticket 08 decided. It shouldn't keep it silently or wipe it.

### A vs B for a level-9 rebuild

- **A (wizard):** no pain points. Preferred for rebuilds: one step per
  screen leaves room for details on each option, such as what a heritage
  grants, without clutter.
- **B (one long page):** better for trying out new builds, because you can
  compare heritages without going back two screens.
- **Open question for stage 7:** can the checklist hub (C) give A's focus
  *and* B's overview?

---

## Key takeaways

1. **`$state` stores choices; `$derived` computes what follows.** It's a
   formula field, and the same idea as ADR 0003.
2. **A plain `let` computes once.** Only `$derived` keeps recomputing.
3. **One checkbox → `bind:checked` → Boolean.** `bind:group` is for radios
   and for sets of checkboxes.
4. **`&&` returns a side, not always a Boolean.** Compare with `!==` when you
   want `true`/`false`.
5. **Progressive disclosure = nested `{#if}`.**
6. **Hiding is not clearing.** What's on screen and what's in state can
   disagree, so the real builder must re-check later picks.

---

## Check yourself

1. You have `let level = $state(1)` and want `proficiencyBonus` to follow it.
   `$state` or `$derived`, and why?
2. What does `let doubled = count * 2;` (no rune) show after `count` changes?
3. Which binding does a single "I agree" checkbox use, and what type is its
   variable?
4. What does `"" && "elf"` give? And `"dwarf" && "elf"`?
5. Why is `heritageId !== "" && characterClassId !== ""` better than
   `heritageId && characterClassId` for `readyForScores`?
6. Name three falsy values.
7. Ability Scores is visible but Class isn't. What's the likely structural
   mistake?
8. You untick a step and its section vanishes. Is the pick inside it gone?
   How would you check?

<details>
<summary>Answers</summary>

1. `$derived`. It can be computed from `level`, so storing it separately would
   go stale (ADR 0003: store choices, derive numbers).
2. Its first value forever. A plain `let` is computed once, when the
   component is built.
3. `bind:checked`, with a Boolean (`$state(false)`).
4. `""` (the left side is falsy, so `&&` returns it). `"elf"` (the left side
   is truthy, so `&&` returns the right side).
5. It always gives a real Boolean, `true` or `false`, instead of a class id
   or an empty string.
6. Any three of `false`, `""`, `0`, `null`, `undefined`.
7. The `{#if}` blocks sit side by side instead of nested, so Ability Scores
   checks its own condition, not whether Class is showing.
8. No. The variable lives in the component, not in the hidden markup. Look at
   the state line.

</details>

---

## Glossary

| Term | Meaning |
|------|---------|
| **Derived value / `$derived`** | A value computed from others that recalculates by itself, like a formula field |
| **Boolean** | A `true` or `false` value |
| **Checkbox** | An input that's on or off |
| **`bind:checked`** | Two-way binding between a checkbox and a Boolean |
| **`&&` (and)** | True only when both sides are; returns one of its sides |
| **`!==` (strict not-equal)** | True when two values differ, with no type conversion |
| **Falsy / truthy** | Values a condition treats as "nothing" (`false`, `""`, `0`, `null`, `undefined`) or "something" (everything else) |
| **Progressive disclosure** | Revealing the next part of a form only once the one before is done |
| **Nested `{#if}`** | An `{#if}` inside another; hiding the outer hides the inner |
| **Placeholder** | A cheap stand-in for a part not built yet, so the flow around it can be tested |

---

## Safe to hand off to AI next time

Copying an existing radio fieldset to a new variant, and adding a state line
that shows every `$state` and `$derived` value.

## Next up: Lesson 04

Stage 7, Variant C, the **checklist hub**: step cards you can open in any
order, with **Picks owed** listed, to test whether one design can have A's
focus and B's overview.
