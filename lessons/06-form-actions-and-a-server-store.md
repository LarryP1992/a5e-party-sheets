# Lesson 06: Form actions and a server-side store

**Dates:** written 2026-12-18, before stage 9; results added 2026-12-29
**Project context:** Ticket 12, *Character creation and level-up flow prototype*, stage 9 (sittings 9a, 9b and 9c)
**Branch:** `prototype/creation-flow` (throwaway; never merged into `main`)

> **This lesson comes first.** Lessons 01–05 were written after the work.
> This one is written before it: learn the ideas, use them all together on a
> toy, then apply them to the level-up page.
>
> 1. **Part 1, the concepts.** Read it. Twelve ideas, each with a tiny example.
> 2. **Part 2, the toy** (sitting 9a). A roll log on a throwaway `/toy` route
>    that uses every concept from Part 1.
> 3. **Part 3** (sitting 9b). The Build moves to the server, and Confirm
>    becomes a form action.
> 4. **Part 4** (sitting 9c). Roll back and No become form actions, then
>    `use:enhance`.
>
> The results, **Findings** and **Mistakes** were added after the three
> sittings. "Not recorded" means the experiment's prediction or result wasn't
> written down. "Tested in a copy" means Claude ran it in a temporary copy of
> the prototype.

## What you'll be able to do after this lesson

- Say **where a line of code runs**, the browser or the server, and where its
  `console.log` shows up.
- Keep data in a **server-only module**, and explain why that data is shared
  by every visitor and lost on restart.
- Write an **HTML form** that sends data with **POST**, and predict exactly
  which fields it sends.
- Write **form actions** that read the form, **check it on the server**, and
  refuse with **`fail()`**.
- Show the server's refusal **on the field**, through the page's **`form`**
  prop.
- Catch a **stale page** (another tab changed the data) with a hidden input.
- Add **`use:enhance`** so the page updates without a full reload, and run
  your own code **after the server answers**.
- Explain **progressive enhancement**: what still works with JavaScript
  turned off.

## The big picture

Until now the Build lived in the browser, in `$state`. Two earlier findings
say it can't stay there:

- **Stage 5:** browser state is lost on reload, and phones throw away
  background tabs.
- **Ticket 08:** one checker, on the server. A disabled button is a
  convenience: anyone can re-enable it in the browser's developer tools.

Stage 9 moves the Build to the server:

```
BEFORE (stage 8)                    AFTER (stage 9)

Browser                             Browser                            Server
+page.svelte                        +page.svelte                       +page.server.ts
  $state levelSteps  ◄─ the record    data.levelSteps    ◄── load ──── getLevelSteps()
  confirmLevel()                      <form ?/confirm>    ── POST ───► actions.confirm    ─┐
  rollBack()                          <form ?/rollBack>   ── POST ───► actions.rollBack   ─┤ check,
  usePreviousNo()                     <form ?/startFresh> ── POST ───► actions.startFresh ─┤ then change
                                                                                           ▼
                                                                       src/lib/server/build-store.ts
                                                                         let levelSteps  ◄─ the record
```

What stays in the browser, decided before starting:

- **The card inputs** (`hpMethod`, `rolledHp`, `choice`,
  `featuresAcknowledged`, `answeredPrevious`) stay in `$state` until Confirm.
  A level is complete or it isn't (stage 8b), so there's nothing partial to
  save. Stage 10's phone check will show whether losing them hurts.
- **Yes** stays in the browser. It only pre-fills the cards; nothing stored
  changes until Confirm.
- **Creation** isn't part of stage 9. Saving creation picks as a draft uses
  the same tools, but what marks a draft finished is a question for the spec.

Reading and writing split like SOQL and DML: **`load` reads** (a GET
request), and **actions write** (a POST request).

### Why form actions, not remote functions

SvelteKit 3 has two ways for a page to send changes to the server:

- **Form actions** are stable and finished. SvelteKit's docs call them
  "feature-complete" and say they "will continue to work".
- **Remote functions** are server functions the page imports and calls like
  local ones. The docs say new development is focused on them, but they're
  still **experimental**, "subject to change without notice", and switched on
  with two config flags.

The project's stack says `load` + form actions, and the map's rule is never to
pick the less stable option. So this lesson uses form actions. Nothing is
wasted: underneath, remote functions use the same forms, POST requests and
form data you learn here. Whether the real site moves to them is a question
for ticket 15.

---

## Part 1: The concepts

### 1. Where code runs

A SvelteKit app runs in two places:

- **The server** is a program on a computer you control. During development
  it's the `pnpm dev` process in your terminal. `+page.server.ts` runs only
  here. Players can't see or change this code.
- **The browser** is the player's Chrome or Safari. `+page.svelte` runs here.
  (It also runs once on the server to draw the first HTML, then again in the
  browser.) Anything that runs here, the player can read and change.

`console.log("hello")` prints a line wherever the code runs. In
`+page.server.ts` it prints in the **terminal** running `pnpm dev`. In
`+page.svelte`'s script it prints in the browser's **developer tools
console**. Apex parallel: `System.debug()`, which goes to the debug log, not
the page.

### 2. A server-only module

A **module** is one `.ts` file. Its `export`s are what other files can
import.

Put a module in a folder named `server`, like `src/lib/server/`, and
SvelteKit **refuses to let browser code import it**. If `+page.svelte` tries,
the build stops with *Cannot import … into code that runs in the browser, as
this could leak sensitive information.* A file named `something.server.ts`
gets the same guard. On the real site this is what keeps database passwords
and the rules engine off players' devices.

### 3. Module-level state: one copy, for everyone, until restart

```ts
// src/lib/server/visits.ts
let visits = 0;

export function countVisit() {
  visits = visits + 1;
  return visits;
}
```

`visits` sits at the **top level** of the module, outside any function. Node
(the program that runs your server) loads the module once and keeps it in
memory. So the variable:

- **survives between requests:** every page load sees the same `visits`;
- **is shared by every visitor:** you, a player on a phone and the GM all
  see the same number;
- **is lost when the server stops:** restart `pnpm dev`, deploy a new
  version, or (during development) save that file, and it starts again
  from 0.

**Apex contrast.** This looks like an Apex `static` variable, but it lives far
longer. An Apex static resets at the end of every transaction. A module
variable lives as long as the server process, across every request from
every user.

That's fine for a prototype and wrong for the real site. One list for
everyone means every Character would share one Build, and a restart wipes it.
The real site keeps the Build in Postgres, as rows per Character (ticket 06).

A module-level **constant** that never changes, like a list of dice sizes, is
harmless to share. The danger is shared data that changes.

### 4. Private data, public functions

```ts
let rolls: number[] = [];                       // not exported: private to this file

export function getRolls() { return rolls; }    // exported: other files call these
export function addRoll(roll: number) { rolls.push(roll); }
export function clearRolls() { rolls = []; }
```

Anything a module doesn't export is **private** to it. Apex parallel: a class
with a `private static` list and `public static` methods. Other files reach
the list only through the functions.

There's a second reason to go through functions: **an import is read-only**.
A file that imported `rolls` itself could `push` to it, but could never write
`rolls = []`. Only the module that owns a `let` can give it a new value.

### 5. HTML forms: what gets sent

```html
<form method="POST" action="?/add">
  <input type="hidden" name="count" value="3" />
  <label><input type="radio" name="die" value="12" /> d12</label>
  <label><input type="radio" name="die" value="20" /> d20</label>
  <input type="number" name="value" />
  <label><input type="checkbox" name="advantage" /> Advantage</label>
  <button>Add roll</button>
</form>
```

- A **`<form>`** groups inputs. Submitting it sends them to the server as one
  **request**: a message from browser to server with a method, an address
  (URL) and a body.
- **`method="POST"`** means "this changes something". The other method,
  **GET**, means "just show me a page". GET is what happens when you visit a
  URL, and it runs `load`.
- **`action="?/add"`** names the form action on this page that receives the
  request (concept 6).
- Each input's **`name`** is the label its value travels under. The body is a
  list of pairs: `count=3&die=20&value=15&advantage=on`. **An input without a
  `name` isn't sent.** That's why stage 8's radios already have
  `name="hpMethod"`: `bind:group` needed it too.

What isn't sent matters as much as what is:

| Input | Sent as | Not sent when |
|---|---|---|
| Text or number box | what's in the box, as text: `value=15` (or `value=` when empty) | never missing, but may be empty |
| Radio group | the picked radio's `value`: `die=20` | nothing is picked |
| Checkbox | `advantage=on` | it's unticked: it's **missing**, not "false" |
| Hidden input | its `value` | — |
| Any input inside an `{#if}` that's false | — | always: it isn't on the page |
| Any `disabled` input | — | always |

- A **hidden input** (`type="hidden"`) is a value the page sends that the
  player neither sees nor types. Use it for something the page knows, such as
  "I'm showing 3 rolls".
- **A `<button>` inside a form submits that form.** That's the default. For a
  button that should only run browser code, like **Yes**, write
  `type="button"`.

Visualforce parallel: an `<apex:form>` whose button posts to the page's
controller.

### 6. Form actions

```ts
// +page.server.ts
import type { Actions } from "./$types";

export const actions = {
  add: async ({ request }) => {
    const formData = await request.formData();
    // read, check, then change
  },
  clear: () => {
    clearRolls();
  },
} satisfies Actions;
```

- **`export const actions`** is an object whose fields are **form actions**:
  functions that run on the server when a form posts to them.
  `action="?/add"` runs `add`, and `action="?/clear"` runs `clear`. These are
  **named actions**. (A page with one form can use a single `default` action
  instead, but a page can't have both.)
- Apex parallel: a controller method that a Visualforce button calls with
  `action="{!save}"`.
- **`({ request })`**: SvelteKit calls the action with an object describing
  the request. The braces take out just its `request` field. You've seen this
  shape before: `let { data } = $props()`.
- **`async` and `await`**: reading the request body takes time; it may still
  be arriving over the network. `await` means "wait here until it's ready". A
  function that uses `await` must be marked `async`. Apex waits for everything
  without being told; JavaScript makes you say so.
- **`satisfies Actions`** tells TypeScript "check that this object is a valid
  set of actions", and keeps the exact type of each one. That's how the page
  will know which messages each action can send back (concept 8). Writing
  `export const actions: Actions = ...` would check the shape too, but throw
  those details away.

### 7. Reading the form: it's always text

```ts
const formData = await request.formData();

formData.get("die");        // "20": a string, even from a number input or a radio
formData.get("advantage");  // "on", or null when unticked
formData.get("missing");    // null: no field with that name was sent
```

**`formData.get(name)`** returns the value as **text**, or **`null`** when no
field with that name was sent. `null` is JavaScript's "deliberately empty",
a cousin of lesson 05's `undefined`; both are falsy. Apex parallel:
`ApexPages.currentPage().getParameters().get('die')` returns a `String`, and
you call `Integer.valueOf()`.

To get a number, use **`Number()`**:

| Value | `Number(value)` |
|---|---|
| `"15"` | `15` |
| `""` (an empty box) | `0` |
| `null` (not sent) | `0` |
| `"abc"` | `NaN` |
| `"2.5"` | `2.5` |

- **`NaN`** means "not a number": the result of a conversion that failed.
  Every comparison with it is false: `NaN >= 1` and `NaN < 1` are both false.
- **`Number.isInteger(x)`** is true only for whole numbers, so it rules out
  `NaN` and `2.5` in one test.
- Lesson 05's trap still applies: `"1" + 1` is `"11"`. Convert first, then do
  arithmetic.
- **`||`** means "or": `a || b` is true when either side is true. It joins
  checks: `!Number.isInteger(value) || value < 1 || value > die` is true when
  *any* of the three is. (Lesson 03 taught `&&`, "and".)

### 8. Checking on the server, and `fail()`

```ts
import { fail } from "@sveltejs/kit";

if (!Number.isInteger(value) || value < 1 || value > die) {
  return fail(400, { valueError: "Enter a number from 1 to " + die });
}
addRoll(/* ... */);   // only reached when every check above passed
```

- **`fail(status, data)`** ends the action with a refusal. The `return` stops
  the function there, so the change below never runs. **Check everything
  first; change last.**
- **The status** is an HTTP status code (lesson 05): **400**, "bad request"
  (the form's data is wrong), or **409**, "conflict" (the data was fine once,
  but the page is out of date; concept 10).
- **The data** is any object you like. It travels back to the page.
- `"Enter a number from 1 to " + die`: `+` with a string joins, so the
  number becomes text (lesson 05).

Salesforce parallel: `record.Roll__c.addError('Enter a number from 1 to 20')`
refuses the save and shows the message beside the field. It's also the
difference between a page layout's required field and a validation rule. The
layout only guides people using that page; the validation rule blocks every
save, from any source. **Disabled buttons are page layouts. Server checks are
validation rules.**

The page reads the refusal through the **`form`** prop:

```svelte
<script lang="ts">
  let { data, form }: PageProps = $props();
</script>

<input type="number" name="value" />
{#if form?.valueError}
  <p class="error">{form.valueError}</p>
{/if}
```

- **`form`** holds what the **last action** sent back: the data of its
  `fail()`, nothing after a success, and `null` before any form was sent.
  Hence the `?.` (lesson 05).
- It holds only the **latest** result, from whichever form ran last. So give
  every message its own key (`dieError`, `valueError`, `message`), and show
  each one where it belongs.

### 9. After an action, `load` runs again

When an action finishes, SvelteKit draws the page again, and that runs `load`
again. So `data` already holds the new list: you don't send it back yourself.

Without extra help (concept 11), this is the browser's own form behaviour, a
**full page load**:

- The browser sends the POST and shows the page that comes back, as if you'd
  typed a new address. The address bar now ends in `?/add`.
- **All `$state` starts fresh**, as on any reload (lesson 02).
- **Reload is a normal visit, not a resend.** By itself, a browser would ask
  to resend the form and then **send the same POST again**. SvelteKit's
  browser code prevents that: when the page loads, it calls
  `history.replaceState`, and the browser forgets that the page came from a
  POST. With JavaScript off, that code never runs, so a resend is still
  possible. (The first version of this lesson got this wrong. See Mistakes.)

### 10. The stale-page check

Open a page in two tabs. Change something in tab A. Tab B still shows the old
data, and nothing tells it. (Live updates are ticket 10's server-sent events,
not this stage.) If B now acts on what it shows, it acts on old information.

The fix: the page **says what it's looking at**, and the server **compares**.

```svelte
<input type="hidden" name="count" value={data.rolls.length} />
```

```ts
if (Number(formData.get("count")) !== getRolls().length) {
  return fail(409, { message: "The log changed in another tab. Reload the page." });
}
```

Salesforce parallel: *"The record you were attempting to edit has been
modified by another user."* Ticket 11 designed the real site's version: every
Character has a `version` number, and a build edit carrying an old version is
refused.

The same check catches a **resubmitted** POST (concept 9): the resent form
still carries the old count.

**A count can match by accident.** If tab A clears a one-roll log and adds a
different roll, the count is 1 again, and tab B's old page is accepted. A
`version` number that only goes up doesn't have this problem, which is why the
real site uses one.

### 11. `use:enhance`: no full reload

```svelte
<script lang="ts">
  import { enhance } from "$app/forms";
</script>

<form method="POST" action="?/add" use:enhance>
```

**`use:enhance`** takes over the submit when JavaScript is running. It sends
the same POST in the background and updates the page in place, with no full
page load:

- **On success** it resets this form's inputs, runs `load` again, and clears
  `form`.
- **On failure** it leaves the inputs as the player left them and sets
  `form`, so the message appears beside them.
- **The page stays loaded, so `$state` survives.** That's the point, and also
  the catch (concept 12).

`use:` attaches a Svelte **action** to an element: a function that runs on
that element when it appears. It's unrelated to form actions despite the
name.

Visualforce parallel: `<apex:commandButton action="{!save}" reRender="log"/>`.
Without `reRender`, the whole page posts back. With it, only part of the page
redraws.

**Progressive enhancement** is the idea behind it: build the page so it works
as plain HTML (a form that posts), then let JavaScript make it smoother. With
JavaScript off, a `use:enhance` form still works, as a full page load. What
only JavaScript runs, such as `onclick`, `$derived`, or a `disabled={...}`
that changes, doesn't.

### 12. Running your code after the server answers

Because the page stays loaded, nothing reloads after a success, so nothing
clears the browser state you wanted cleared, like stage 8's `clearInputs()`.
The form reset clears inputs **bound inside that form** (Svelte copies the
reset into their `$state`), but not other `$state`, and not other forms'
inputs. So you hand `use:enhance` a function:

```ts
import type { SubmitFunction } from "$app/forms";

const countSuccess: SubmitFunction = () => {
  return async ({ result, update }) => {
    await update();
    if (result.type === "success") {
      added = added + 1;
    }
  };
};
```

```svelte
<form method="POST" action="?/add" use:enhance={countSuccess}>
```

Read it from the outside in:

- **`const countSuccess: SubmitFunction = () => { ... }`** is an arrow
  function stored under a name, with a type so TypeScript knows the shape
  SvelteKit expects. Lesson 05's `function name() {}` is the same idea written
  another way.
- **The outer function runs when the player submits.** It could cancel the
  submit, but here it only **returns the inner function**: code to run later.
- **The inner function runs when the server has answered.** SvelteKit passes
  it an object, and the braces take out `result` (the answer) and `update`
  (concept 11's default behaviour).
- **`await update()`** does what a plain `use:enhance` would: reset, run
  `load`, set `form`. It's work that takes time, so wait for it.
- **`result.type`** says how it went: `"success"`, `"failure"` (a `fail()`),
  `"redirect"` or `"error"`. Apex parallel: `Database.SaveResult.isSuccess()`.

A function you hand over for someone else to run later is a **callback**.
Apex parallel: Batch Apex's `finish()` method, which the platform runs when
the batch is done.

---

## Part 2: The toy, a roll log (sitting 9a)

One throwaway route that uses all twelve concepts: a log of dice rolls kept on
the server. Build it in five steps and run it after each one. Delete it before
the commit.

```
src/lib/server/toy-store.ts       the list and its functions        (concepts 2–4)
src/routes/toy/+page.server.ts    load and the actions              (6–10)
src/routes/toy/+page.svelte       the forms and the log             (5, 8, 11, 12)
```

For the experiments, open the developer tools' **Network** tab and tick
**Preserve log**, so a full page load doesn't wipe the list. Click a request
to see its **Payload** (what was sent) and **Response** (what came back).

### Step T1: the store, `load` and the log

`src/lib/server/toy-store.ts` (new folder `server`, new file):

```ts
export type Roll = { die: number; value: number; advantage: boolean };

let rolls: Roll[] = [{ die: 20, value: 15, advantage: false }];

export function getRolls() {
  return rolls;
}

export function addRoll(roll: Roll) {
  rolls.push(roll);
}

export function clearRolls() {
  rolls = [];
}
```

The list starts with one roll so the page has something to show.

`src/routes/toy/+page.server.ts`:

```ts
import { getRolls } from "#lib/server/toy-store.ts";
import type { PageServerLoad } from "./$types";

export const load: PageServerLoad = () => {
  console.log("load ran:", getRolls().length, "rolls");
  return { rolls: getRolls() };
};
```

- This `load` has a body with braces and a `return`, because it does two
  things. Lesson 05's `() => ({ ... })` only returned.
- `console.log` with several values prints them separated by spaces:
  `load ran: 1 rolls`.

`src/routes/toy/+page.svelte`:

```svelte
<script lang="ts">
  import type { PageProps } from "./$types";

  let { data }: PageProps = $props();
</script>

<h1>Toy: roll log</h1>

<h2>Log</h2>
<ul>
  {#each data.rolls as roll}
    <li>d{roll.die}: {roll.value} {#if roll.advantage}(advantage){/if}</li>
  {/each}
</ul>
```

There's no key on the `{#each}`: two rolls can be identical (two d20s of 15),
and a key must be unique. That's fine here because the list only grows or
empties, never reorders.

| Try this | Your prediction | What happened |
|---|---|---|
| Open `/toy`, then reload it twice. Watch the terminal | Skipped | Skipped |
| Import `getRolls` into `+page.svelte` | Skipped | Skipped |
| Stop `pnpm dev` and start it again | Skipped | Skipped: nothing can change the list until T2, so a restart looks the same |

### Step T2: a form and an action, with no checks yet

`+page.server.ts`: import `addRoll` and the `Actions` type, then add the
actions below `load`.

```ts
import { getRolls, addRoll } from "#lib/server/toy-store.ts";
import type { Actions, PageServerLoad } from "./$types";

// load as before

export const actions = {
  add: async ({ request }) => {
    const formData = await request.formData();
    const die = Number(formData.get("die"));
    const value = Number(formData.get("value"));
    const advantage = formData.get("advantage") === "on";
    console.log("add ran:", die, value, advantage);
    addRoll({ die: die, value: value, advantage: advantage });
  },
} satisfies Actions;
```

- `formData.get("advantage") === "on"` turns "ticked or missing" into
  `true` or `false`.
- No checks yet, on purpose: see what gets through.

`+page.svelte`: add the form above `<h2>Log</h2>`.

```svelte
<form method="POST" action="?/add">
  <fieldset>
    <legend>Die</legend>
    <label><input type="radio" name="die" value="12" /> d12</label>
    <label><input type="radio" name="die" value="20" /> d20</label>
  </fieldset>
  <label>
    Roll:
    <input type="number" name="value" />
  </label>
  <label>
    <input type="checkbox" name="advantage" />
    Advantage
  </label>
  <button>Add roll</button>
</form>
```

There's no `bind:` here. The form sends whatever is in the inputs, and the
toy doesn't need their values in the browser.

| Try this | Your prediction | What happened |
|---|---|---|
| Add a d20 roll of 12. Watch the terminal: which line prints first, `add ran` or `load ran`? | Not recorded | Not recorded |
| Look at the address bar after adding | Not recorded | It ends in `?/add` |
| In Network, find the POST. What's in its Payload? | Not recorded | Not recorded |
| Press reload right after adding | Not recorded | No resend prompt and no duplicate (seen in T4). Tested in a copy: the reload arrives as a GET |
| Add with no die picked and the box empty | Not recorded | `d0: 0` is added to the log. A d20 roll of 77 got in too |
| Open `/toy` in a second browser (Safari, or a private window) | Not recorded | Not recorded |
| Add a blank line to `toy-store.ts` and save it | Not recorded | Not recorded |

### Step T3: check on the server, refuse with `fail()`

`+page.server.ts`: import `fail`, add a list of the allowed dice, and replace
the body of `add` with read → check → change.

```ts
import { fail } from "@sveltejs/kit";

const dice = [12, 20];

// inside actions:
  add: async ({ request }) => {
    const formData = await request.formData();

    const die = dice.find((d) => d === Number(formData.get("die")));
    if (!die) {
      return fail(400, { dieError: "Pick a die" });
    }

    const value = Number(formData.get("value"));
    if (!Number.isInteger(value) || value < 1 || value > die) {
      return fail(400, { valueError: "Enter a number from 1 to " + die });
    }

    addRoll({ die: die, value: value, advantage: formData.get("advantage") === "on" });
  },
```

- **Why `dice.find(...)`**, not just `Number(formData.get("die"))`: the
  server trusts only its own list. `.find()` hands back the server's copy, or
  `undefined` when the sent value isn't on it (say, a tampered `die=7`). After
  `if (!die) return ...`, TypeScript knows `die` is a number (narrowing,
  lesson 05).
- The range check uses `die`, so a d12 roll of 15 is refused but a d20 roll
  of 15 isn't.

`+page.svelte`: take `form` from the props too, and add a message under each
field.

```svelte
let { data, form }: PageProps = $props();
```

```svelte
  </fieldset>
  {#if form?.dieError}
    <p class="error">{form.dieError}</p>
  {/if}
  <label>
    Roll:
    <input type="number" name="value" />
  </label>
  {#if form?.valueError}
    <p class="error">{form.valueError}</p>
  {/if}
```

```svelte
<style>
  .error {
    color: red;
  }
</style>
```

| Try this | Your prediction | What happened |
|---|---|---|
| Add with no die picked | The die message appears in red | "Pick a die" in red |
| Add a d12 roll of 15. What's left in the inputs afterwards? | The value message appears in red, with 1 to 12 | "Enter a number from 1 to 12" in red. The picked die is lost and must be picked again: the whole page reloaded |
| Add a d20 roll of 15 | The roll is accepted | Not recorded |
| In the Elements tab, change a radio's `value` to `7`, pick it and add | Not recorded | Sent directly to the server as `die=7`: refused with "Pick a die" |
| Status code of a refused POST in Network | Not recorded | 400 (from the same direct test) |

### Step T4: the stale-page check, and a second action

`+page.server.ts`: import `clearRolls`. Make the stale-page check the first
check in `add`, and add a `clear` action.

```ts
  add: async ({ request }) => {
    const formData = await request.formData();

    if (Number(formData.get("count")) !== getRolls().length) {
      return fail(409, { message: "The log changed in another tab. Reload the page." });
    }

    // the die and value checks, and addRoll, as before
  },

  clear: () => {
    clearRolls();
  },
```

`clear` has no check: emptying the log does the same thing whatever the page
showed.

`+page.svelte`: a hidden input as the form's first line, a message under
the button, and a second form below the log.

```svelte
<form method="POST" action="?/add">
  <input type="hidden" name="count" value={data.rolls.length} />
```

```svelte
  <button>Add roll</button>
  {#if form?.message}
    <p class="error">{form.message}</p>
  {/if}
</form>
```

```svelte
<form method="POST" action="?/clear">
  <button>Clear the log</button>
</form>
```

| Try this | Your prediction | What happened |
|---|---|---|
| Open two tabs. Add in tab A, then add in tab B without reloading | Not recorded | Refused. Adding again in tab B without reloading then **works** |
| Add a roll, then press reload and resend | Not recorded | No resend prompt appears. Sending the same POST twice directly: the second gets a 409 |
| Clear the log in tab A, then add in tab B | Not recorded | The message appears, and the log in tab B becomes empty |
| Look at the Payload of an add | Not recorded | Not recorded |

**Why adding again worked, and why the log emptied.** The refusal redraws the
whole page, and that runs `load`. Tab B then shows the current log and carries
the current count, so the next try matches. In T5 a refusal no longer runs
`load`, so tab B stays blocked until you reload it.

### Step T5: `use:enhance` and a callback

`+page.svelte`, the script:

```svelte
<script lang="ts">
  import { enhance } from "$app/forms";
  import type { SubmitFunction } from "$app/forms";
  import type { PageProps } from "./$types";

  let { data, form }: PageProps = $props();

  let added = $state(0);

  const countSuccess: SubmitFunction = () => {
    return async ({ result, update }) => {
      await update();
      if (result.type === "success") {
        added = added + 1;
      }
    };
  };
</script>
```

The markup: `use:enhance` on both forms, the callback on the add form only,
and a line that shows the counter.

```svelte
<form method="POST" action="?/add" use:enhance={countSuccess}>
```

```svelte
<form method="POST" action="?/clear" use:enhance>
```

```svelte
<p>Rolls added since this page loaded: {added}</p>
```

`added` stands in for "browser state that should change after a success":
on the level-up page, that's `clearInputs()`.

| Try this | Your prediction | What happened |
|---|---|---|
| Add three rolls. Watch `added`, the address bar and the inputs | Not recorded | The counter goes up with the log |
| Press reload. What happens to `added`? | Not recorded | The counter goes back to 0. The log stays |
| Add a d12 roll of 15. What's left in the inputs now (compare with T3)? | Not recorded | The message appears and everything stays: the inputs, the counter and the log |
| In Network, compare an add's request type and Response with T2's | Not recorded | Not recorded |
| Turn JavaScript off (developer tools, Cmd+Shift+P, "Disable JavaScript") and add a roll | Not recorded | Not recorded |
| With JavaScript still off, does `added` change? | Not recorded | No |

Turn JavaScript back on, then delete the toy:
`src/routes/toy/` and `src/lib/server/toy-store.ts`. Keep the `src/lib/server/`
folder: Part 3 puts the Build there.

---

## Part 3: The Build moves to the server, and Confirm becomes an action (sitting 9b)

What changes, file by file:

```
src/lib/server/build-store.ts   NEW: LevelStep (now with hpMethod), levelSteps, four functions
+page.server.ts                 load also returns levelSteps · new actions.confirm
+page.svelte                    levelSteps comes from data · form prop
                                the cards and Review wrapped in <form ?/confirm>
                                name attributes · a hidden level · server messages on the fields
                                confirmLevel() deleted
```

### Piece A: the store

`src/lib/server/build-store.ts`:

| Toy | Real | Why the change |
|---|---|---|
| `type Roll` | `type LevelStep` | the page's type, moved, plus `hpMethod` |
| `let rolls: Roll[] = [...]` | `let levelSteps: LevelStep[] = [...]` | starts with level 1, as the page did |
| `getRolls()` | `getLevelSteps()` | same |
| `getRolls().length` | `getCurrentLevel()` | the level is the count of **active** steps |
| `addRoll(roll)` | `addLevelStep(step)` | same |
| `clearRolls()` → `rolls = []` | `keepActiveSteps()` → `levelSteps = levelSteps.filter(...)` | stage 8c's No, moved |

```ts
export type LevelStep = {
  level: number;
  hpMethod: string;
  hp: number;
  choice: string;
  active: boolean;
};

let levelSteps: LevelStep[] = [
  { level: 1, hpMethod: "max", hp: 12, choice: "", active: true },
];

export function getLevelSteps() {
  return levelSteps;
}

export function getCurrentLevel() {
  return levelSteps.filter((step) => step.active).length;
}

export function addLevelStep(step: LevelStep) {
  levelSteps.push(step);
}

export function keepActiveSteps() {
  levelSteps = levelSteps.filter((step) => step.active);
}
```

- **`hpMethod`** carries out stage 8c's finding: store *how* HP was gained,
  so Yes can restore it exactly. Level 1 is `"max"`, because first level takes
  the hit die's maximum.
- **`getCurrentLevel()`** is the server's copy of the page's `currentLevel`.
  The page keeps its own copy for display. Two copies of a one-line rule are
  acceptable in a throwaway; on the real site, ticket 07's engine is the one
  copy, and it runs on the server.
- **`keepActiveSteps()`** reassigns `levelSteps`, so it must live in the
  module that owns the `let` (concept 4).

### Piece B: `load` returns the Build

`+page.server.ts`. The import line, and `levelSteps` added to what `load`
returns:

```ts
import { getLevelSteps } from "#lib/server/build-store.ts";

export const load: PageServerLoad = () => ({
  berserkerLevels,
  berserkerHitDie,
  berserkerHpAverage,
  levelSteps: getLevelSteps(),
});
```

`levelSteps: getLevelSteps()` needs the `name: value` form. The other three
are short for `berserkerLevels: berserkerLevels`, and so on, which only works
when the name and the variable match.

### Piece C: the page reads the Build from `data`

`+page.svelte`, the top of the script:

| Before | After |
|---|---|
| `let { data }: PageProps = $props();` | `let { data, form }: PageProps = $props();` |
| `type LevelStep = { ... };` | *(deleted: the type now comes from `load`)* |
| `let levelSteps: LevelStep[] = $state([ ... ]);` | `let levelSteps = $derived(data.levelSteps);` |

- **`$derived(data.levelSteps)`** keeps the name `levelSteps`, so
  `currentLevel`, `previousStep` and the Build list work unchanged. When
  `load` runs again after an action, `data` changes and everything that
  depends on it follows.
- The page no longer owns the list, so it can't change it. Roll back and No
  will misbehave until Part 4. Ignore them for now.

### Piece D: the `confirm` action

`+page.server.ts`. Import `fail`, the `Actions` type and the store's other
functions, then build the action in five parts, in this order.

```ts
import { fail } from "@sveltejs/kit";
import {
  getLevelSteps,
  getCurrentLevel,
  addLevelStep,
  keepActiveSteps,
} from "#lib/server/build-store.ts";
import type { Actions, PageServerLoad } from "./$types";
```

(`keepActiveSteps` is used in Part 4. Importing it now is harmless.)

**D1. Read the form, and check the page isn't stale.**

| Toy | Real |
|---|---|
| `Number(formData.get("count")) !== getRolls().length` | `!nextLevel \|\| Number(formData.get("level")) !== nextLevel.level` |
| `fail(409, { message: "The log changed..." })` | `fail(409, { message: "This page is out of date. Reload it." })` |

```ts
export const actions = {
  confirm: async ({ request }) => {
    const formData = await request.formData();
    const nextLevel = berserkerLevels.find(
      (berserkerLevel) => berserkerLevel.level === getCurrentLevel() + 1,
    );

    if (!nextLevel || Number(formData.get("level")) !== nextLevel.level) {
      return fail(409, { message: "This page is out of date. Reload it." });
    }
```

- The page sends the level it's showing (Piece E). The server works out the
  real next level and compares.
- `!nextLevel` also refuses when there's no next level left.
- After this `if`, TypeScript knows `nextLevel` is defined, even inside the
  arrow functions further down.

**D2. Work out the HP from the method, then check it.**

```ts
    let hpMethod = "";
    let hp = 0;
    if (formData.get("hpMethod") === "average") {
      hpMethod = "average";
      hp = berserkerHpAverage;
    } else if (formData.get("hpMethod") === "rolled") {
      hpMethod = "rolled";
      hp = Number(formData.get("rolledHp"));
    }
    if (!Number.isInteger(hp) || hp < 1 || hp > berserkerHitDie) {
      return fail(400, {
        hpError: "Take the average, or enter a roll from 1 to " + berserkerHitDie,
      });
    }
```

- **The page doesn't send `hpGained`.** The server works out HP itself:
  the average from its own stub data, a roll from the box. Anything the page
  sends can be edited, so the server never takes "average, and by the way
  it's 12" on trust.
- **`else if`** is Apex's syntax: a second test, tried only when the first
  failed. If neither matches (no method picked), `hp` stays `0` and the check
  refuses it.
- Toy line → real line: `value` → `hp`, and `die` → `berserkerHitDie`.

**D3. Check Acknowledged.**

```ts
    if (formData.get("acknowledged") !== "on") {
      return fail(400, { featuresError: "Tick Acknowledged once you've read the new features" });
    }
```

An unticked box isn't sent, so `get` returns `null`, which isn't `"on"`.

**D4. Check the choice against the server's own options.**

| Toy | Real |
|---|---|
| `dice.find((d) => d === Number(formData.get("die")))` | `nextLevel.options.find((option) => option === formData.get("choice"))` |
| `if (!die)` | `if (!choice)` |
| `{ dieError: "Pick a die" }` | `{ choiceError: "Pick one of the options" }` |

```ts
    const choice = nextLevel.options.find(
      (option) => option === formData.get("choice"),
    );
    if (!choice) {
      return fail(400, { choiceError: "Pick one of the options" });
    }
```

No `Number()` this time: the options are text, and so is the form value.

**D5. Revive the previous step, or add a new one.** This is stage 8c's
`confirmLevel()`, moved to the server.

| Page (stage 8c) | Server (now) |
|---|---|
| `previousStep` (a `$derived`) | `const previousStep = getLevelSteps().find(...)` |
| `previousStep.hp = hpGained;` | `previousStep.hp = hp;` |
| `levelSteps.push({ ... })` | `addLevelStep({ ... })` |
| `level: currentLevel + 1` | `level: nextLevel.level` |
| `clearInputs();` | *(stays on the page: Part 4, Piece H)* |

```ts
    const previousStep = getLevelSteps().find(
      (step) => step.level === nextLevel.level && !step.active,
    );
    if (previousStep) {
      previousStep.hpMethod = hpMethod;
      previousStep.hp = hp;
      previousStep.choice = choice;
      previousStep.active = true;
    } else {
      addLevelStep({
        level: nextLevel.level,
        hpMethod: hpMethod,
        hp: hp,
        choice: choice,
        active: true,
      });
    }
  },
} satisfies Actions;
```

- The server can't read the page's `$derived previousStep`, so it finds the
  step itself, with the same test.
- **Every check comes before this part.** A refused level changes nothing.

### Piece E: the form on the page

The `{:else}` branch now looks like this. Everything in it goes inside one
form:

```
{:else}
  <form ?/confirm>                      ← E1
    hidden input: level                 ← E2
    Hit points card                     ← E3: name on the roll box, server message
    New features card                   ← E4: name on the checkbox, server message
    choice card                         ← E5: server message
    Review                              ← E6: Confirm submits; stale message
  </form>
{/if}
```

**E1. Wrap the branch in a form.** Right after `{:else}`, and right before
the closing `{/if}` of the `{#if previousStep && !answeredPrevious}` block:

```svelte
  {:else}
    <form method="POST" action="?/confirm">
      <!-- the four cards, unchanged, indented one step -->
    </form>
  {/if}
```

**E2. Send the level the page is showing.** The form's first line:

```svelte
      <input type="hidden" name="level" value={nextLevel.level} />
```

**E3. Hit points card.** Give the roll box a `name`. The radios already have
one.

```svelte
              <input
                class:invalid={hpError}
                type="number"
                name="rolledHp"
                min="1"
                max={data.berserkerHitDie}
                bind:value={rolledHp}
              />
```

Then, just before `</fieldset>` (after the `{/if}` that closes
`{#if hpMethod === "rolled"}`), add the server's message:

```svelte
          {#if form?.hpError}
            <p class="error">{form.hpError}</p>
          {/if}
```

It sits outside the `rolled` block so it also shows when no method was
picked. It must also be outside because the refusal reloads the page: that
empties `hpMethod`, so anything inside the `rolled` block is hidden. The page's
own `hpError` line stays inside the block: it's the quick hint while
typing, and the server's message is the rule.

**E4. New features card.** A `name` on the checkbox, and a message after its
`<label>`:

```svelte
        <label>
          <input type="checkbox" name="acknowledged" bind:checked={featuresAcknowledged} />
          Acknowledged
        </label>
        {#if form?.featuresError}
          <p class="error">{form.featuresError}</p>
        {/if}
```

**E5. The choice card.** The radios already have `name="choice"`. Add a
message just before `</fieldset>`:

```svelte
          {#if form?.choiceError}
            <p class="error">{form.choiceError}</p>
          {/if}
```

**E6. Review.** Confirm loses its `onclick` and becomes the form's submit
button. `disabled` stays: it's still the convenience, and the server is now
the rule. Add the stale-page message after the closing `</p>`:

```svelte
          <button disabled={!readyToConfirm}>
            Confirm level {nextLevel.level}
          </button>
        </p>
        {#if form?.message}
          <p class="error">{form.message}</p>
        {/if}
```

Then delete `function confirmLevel() { ... }` from the script. Its work now
happens in Piece D.

### The experiments (9b)

| Try this | Your prediction | What happened |
|---|---|---|
| Confirm level 2. Which `$state` is reset afterwards, and why? | Not recorded | Not recorded |
| Confirm level 2, then reload | Not recorded | The level is still in the Build |
| Restart `pnpm dev` | Not recorded | The Build is reset. Nothing is kept |
| Open a second tab. Confirm level 3 in tab A, then confirm in tab B | Not recorded | Tab B reloads fully and says "This page is out of date. Reload it." |
| Confirm a level, then press reload and resend | Not recorded | Not recorded here. In the toy, reload never resent the form |
| Pick "I rolled" and type 15. In the Elements tab, delete Confirm's `disabled` and click it | Not recorded | The **browser** blocks it with a pop-up, "Value must be less than or equal to 12", because of `max="12"`. With `max` deleted too, the server refuses it and its message appears |
| After that refusal, what's left in the cards? | Not recorded | Nothing. Even Acknowledged is unticked |
| In Network, the Payload of a Confirm. Which fields are there with "average"? With "I rolled"? | Not recorded | Not recorded |

---

**Three layers guard the roll, and only the last one is a rule:**

| Layer | What it does | Can the player remove it? |
|---|---|---|
| `disabled`, and the red hint while typing | the page's guidance | yes |
| `min` and `max` | the browser's own check, before it sends the form | yes |
| The `confirm` action | the server's check | **no** |

## Part 4: Roll back, No, and `use:enhance` (sitting 9c)

### Piece F: the `rollBack` and `startFresh` actions

`+page.server.ts`, after `confirm`, inside `actions`:

| Page (stage 8c) | Server (now) |
|---|---|
| `rollBack()` finds the top step and sets `active = false` | the same, plus a stale-page check and a level-1 check |
| `usePreviousNo()` → `levelSteps = levelSteps.filter(...)` | `startFresh` → `keepActiveSteps()` |
| `clearInputs();` | *(stays on the page: Piece H)* |

```ts
  rollBack: async ({ request }) => {
    const formData = await request.formData();
    const currentLevel = getCurrentLevel();

    if (Number(formData.get("level")) !== currentLevel) {
      return fail(409, { rollBackError: "This page is out of date. Reload it." });
    }
    if (currentLevel === 1) {
      return fail(400, { rollBackError: "Level 1 can't be rolled back." });
    }

    const top = getLevelSteps().find((step) => step.level === currentLevel);
    if (top) {
      top.active = false;
    }
  },

  startFresh: () => {
    keepActiveSteps();
  },
```

- **The stale-page check matters most here.** A stale tab showing "Roll back
  level 4" while the server is at 3 would otherwise roll back level 3.
- **The level-1 check:** the page hides Roll back at level 1, but hidden
  isn't a rule. Only a hand-made request reaches this check, and hand-made
  requests are exactly what server checks are for.
- **Its own message key, `rollBackError`**, because `form` holds whichever
  action ran last (concept 8). A Roll back refusal belongs beside Roll back,
  not under Confirm.
- **`startFresh` has no check.** Deleting inactive steps twice deletes nothing
  the second time. The real site checks the Character's `version` on every
  build edit (ticket 11); the prototype checks only where a stale page does
  visible harm.

### Piece G: their forms on the page

**G1. Roll back.** Replace the button and its `{#if}`:

```svelte
{#if currentLevel !== 1}
  <form method="POST" action="?/rollBack">
    <input type="hidden" name="level" value={currentLevel} />
    <button>Roll back level {currentLevel}</button>
  </form>
{/if}
{#if form?.rollBackError}
  <p class="error">{form.rollBackError}</p>
{/if}
```

The message sits outside the `{#if}` so it still shows if the refusal comes
at level 1.

**G2. The question card.** Yes and No go inside one form. No submits it;
Yes is `type="button"`, so it only runs its browser code:

```svelte
      <form method="POST" action="?/startFresh">
        <button type="button" onclick={usePreviousYes}>Yes, pre-fill them</button>
        <button>No, start fresh</button>
      </form>
```

**G3. The script.** Delete `function rollBack()` and
`function usePreviousNo()`. In `usePreviousYes`, restore the stored method
instead of always picking "I rolled":

| Before | After |
|---|---|
| `hpMethod = "rolled";` | `hpMethod = previousStep.hpMethod;` |

### The experiments, before `use:enhance` (9c)

| Try this | Your prediction | What happened |
|---|---|---|
| Confirm up to level 4. Roll back to 3, Yes, change the pick, Confirm | Not recorded | Works: level 4 is updated in place |
| Roll back to 3, No | Not recorded | Level 4 is deleted from the Build |
| Roll back twice (4 → 2). Yes at 3 and Confirm. Does the question appear for 4? | Not recorded | Yes: the reload reset `answeredPrevious` |
| Take the average at level 2, roll back, Yes. Which method is picked? | Not recorded | "I rolled", with 7: the G3 change to `usePreviousYes` was missed. After the fix, the average is picked |
| Two tabs at level 4. Roll back in tab A, then in tab B | Not recorded | "This page is out of date. Reload it." |

### Piece H: `use:enhance`, and clearing the inputs after a success

Without `use:enhance`, every submit reloaded the page, and the reload reset
all `$state`. That did `clearInputs()`'s job for free. With `use:enhance`, the
page stays, so the inputs must be cleared on purpose:

- After **Confirm**, the form reset clears the bound card inputs, but not
  `answeredPrevious`, which isn't bound to any input.
- After **Roll back** or **No**, the reset clears *that* form, not the
  cards' form. Picks you'd started would carry over to the level below.

Stage 8 called `clearInputs()` at the end of `confirmLevel()` and
`rollBack()`. Now it runs after the server says yes.

**H1. The imports**, at the top of the script:

```ts
  import { enhance } from "$app/forms";
  import type { SubmitFunction } from "$app/forms";
```

**H2. The callback**, after `function clearInputs() { ... }`:

| Toy | Real |
|---|---|
| `const countSuccess: SubmitFunction` | `const clearOnSuccess: SubmitFunction` |
| `added = added + 1;` | `clearInputs();` |

```ts
  const clearOnSuccess: SubmitFunction = () => {
    return async ({ result, update }) => {
      await update();
      if (result.type === "success") {
        clearInputs();
      }
    };
  };
```

**H3. Attach it to all three forms:**

```svelte
<form method="POST" action="?/confirm" use:enhance={clearOnSuccess}>
<form method="POST" action="?/rollBack" use:enhance={clearOnSuccess}>
<form method="POST" action="?/startFresh" use:enhance={clearOnSuccess}>
```

On a refusal, nothing is cleared: `update()` shows the message, and the picks
stay for the player to fix.

**H4. Make "done" mean "a legal pick".** This step was added during the
sitting. With plain `use:enhance` and no callback, the level 3 Archetype card
said "done" with nothing selected:

1. Yes at level 4 put `"Ability Score Increase"` in `choice`.
2. Roll back no longer reloaded the page, so `choice` kept that value.
3. Level 3 has no such option, so no radio was selected.
4. The card only checked `choice !== ""`, and the old value isn't empty.

The callback clears the old value. The check was still too weak, so ask the
real question instead, below `hpDone`:

```ts
  let choiceDone = $derived(
    nextLevel !== undefined && nextLevel.options.includes(choice),
  );
```

**`.includes(x)`** is true when the list contains `x`. Apex parallel:
`List.contains()`. Use `choiceDone` in place of `choice !== ""` in
`readyToConfirm`, in the card's `class:done`, and in its `(done)` label.

### The experiments, with `use:enhance` (9c)

| Try this | Your prediction | What happened |
|---|---|---|
| Repeat "roll back twice, Yes at 3, Confirm". Does the question appear for 4 now? | Not recorded | Tested in a copy: yes. The callback resets `answeredPrevious` |
| Start picks for level 4, then roll back to 3. What's in the cards? | Not recorded | Tested in a copy: the question appears. After No, the cards are empty |
| Delete Confirm's `disabled` again and submit an HP of 15. What's left in the cards (compare with 9b)? | Not recorded | Tested in a copy: everything stays, with the server's message (`max` was deleted too) |
| In Network, compare a Confirm with 9b's | Not recorded | Not recorded |
| Turn JavaScript off and level up from 2 to 3 | Not recorded | **Not possible.** Read from the server's HTML: Confirm arrives `disabled`, and the roll box is missing. Only JavaScript can change either |
| With JavaScript off: Roll back, then No. Then Yes | Not recorded | Not recorded |

---

## Findings

These are also a dated comment on ticket 12.

1. **The Build can live on the server.** It survives a reload, and a restart
   wipes it because the store is only memory. Confirm, Roll back and No are
   form actions. Yes stays in the browser, because it only pre-fills.
2. **The server check is the only rule.** A player can remove `disabled` and
   `max` in the developer tools. The action still refused the roll.
3. **Every form that changes a level sends the level it's showing**, and the
   server refuses a stale one. A plain count can match by accident, so the
   real site uses the Character's `version`.
4. **A refusal must not lose the player's picks.** Without `use:enhance`, one
   bad roll cleared every card. With it, the picks stay.
5. **"Done" must come from the legal options**, not from a field that isn't
   empty.
6. **Storing the HP method works.** Yes restores average or rolled exactly.
7. **Leveling up needs JavaScript.** Confirm arrives disabled, and the roll box
   only appears once "I rolled" is picked. Whether the real site requires
   JavaScript is still to be decided.
8. **Pain point for stage 10:** the roll box starts at `0`, so typing 16 shows
   `016`.

## Mistakes

| What happened | Why | Fix, and what to remember |
|---|---|---|
| Every valid level was refused with "Tick Acknowledged" | The action read `formData.get("acknoledged")`, a misspelled name | Field names are plain strings, so TypeScript can't check them. When a form check always fails, compare the input's `name` with the name in `get()` first |
| "I rolled" was always refused | `name="rolledHp"` was put on the radio, not on the number box. The instruction said only "the roll box" | The radio is `hpMethod`; the number box is `rolledHp` |
| The server's HP refusal didn't appear | Its message was inside `{#if hpMethod === "rolled"}`, and the reload had emptied `hpMethod` | Put a server message where it shows whatever the browser state is |
| The browser's pop-up looked like the server's refusal | `max="12"` stops the submit before anything is sent | Look for the POST in the Network tab. No POST means the server never saw it |
| Yes still picked "I rolled" after an average | `usePreviousYes` still said `hpMethod = "rolled"` | Use `previousStep.hpMethod`. Both are valid strings, so only trying it shows the bug |
| A card said "done" with nothing selected | An old `choice` from another level wasn't empty | Clear after a success, and check against the options (H4) |
| `satisfies Actions` was dropped in T3 | Lost while replacing the action | Nothing broke, so nothing warned. Check the end of a block after replacing it |
| The lesson said reload would resend the form | It described a plain browser and missed what SvelteKit does on load | Concept 9 is corrected. Test a claim about the browser before teaching it |

---

## Key takeaways

1. **Browser code is a suggestion; server code is the rule.** Disabled
   buttons are page layouts. Server checks are validation rules.
2. **Module-level state is one copy, for everyone, until restart.** Fine for
   a prototype, never for real records.
3. **A form sends text, and only what's named, on the page, enabled, and
   (for checkboxes) ticked.** Convert with `Number()`, and remember `NaN`.
4. **Check everything, then change.** `return fail(...)` before any change,
   so a refusal changes nothing.
5. **Trust the server's own copy.** Look the sent value up in the server's
   list (`.find()`), and work out derived numbers (HP from the method) on the
   server.
6. **Make the page say what it's looking at.** A hidden input lets the
   server refuse a stale page or a resubmitted POST.
7. **`load` reads (GET); actions write (POST).** After an action, `load` runs
   again by itself.
8. **`use:enhance` keeps the page, and its state.** Clear what needs clearing
   in a callback, after a success only.
9. **Progressive enhancement:** plain HTML first, JavaScript to make it
   smoother. A button that starts `disabled` breaks this, because only
   JavaScript can enable it.
10. **Ask the real question.** "Is this pick legal here?" is safer than "is
    this field filled in?"

---

## Check yourself

1. Where does a `console.log` in `+page.server.ts` print? One in
   `+page.svelte`'s script?
2. You add a roll in Chrome, then open `/toy` in Safari on the same
   computer. What does Safari show, and why is that wrong for the real site?
3. How long does an Apex `static` variable live? A module-level `let`?
4. A form has an unticked checkbox named `advantage`. What does
   `formData.get("advantage")` return?
5. What do `Number("")` and `Number("abc")` give? Which one slips past
   `value < 1 || value > 12`, and what catches it?
6. Why does the toy look the die up with `dice.find(...)` instead of using
   `Number(formData.get("die"))` directly?
7. An action calls `addRoll(...)` and then checks the value. What's wrong?
8. Why does every message in `fail()` data get its own key?
9. Tabs A and B both show 2 rolls. A adds one, then B adds one. What happens
   with the count check, and what would happen without it?
10. After a POST without `use:enhance`, you press reload. What does the
    browser do? When could a duplicate still be sent, and what stops it?
11. A refused submit keeps the inputs with `use:enhance`. Why are they empty
    without it?
12. A button inside a form should only run browser code. What do you write?
13. In `countSuccess`, which part runs when the player clicks, and which runs
    when the server answers?
14. Why can't `build-store.ts` just export `levelSteps` and let an action
    write `levelSteps = levelSteps.filter(...)`?
15. Why doesn't the page send `hpGained` to the server?

<details>
<summary>Answers</summary>

1. The terminal running `pnpm dev`. The page's script runs in the browser
   (its log is in the developer tools console), and also once on the server
   for the first HTML, so it can show up in both.
2. Your roll. The module's list is one copy, shared by every visitor. On the
   real site every Character would share one Build, and a restart would wipe
   it, so the real site stores Builds in Postgres.
3. An Apex static lives for one transaction. A module-level `let` lives as
   long as the server process, across every request from every visitor.
4. `null`. An unticked checkbox isn't sent at all.
5. `0` and `NaN`. `NaN` slips past, because every comparison with `NaN` is
   false. `!Number.isInteger(value)` catches it (and `0` fails `value < 1`).
6. The server trusts only its own list. A tampered form could send `die=7`.
   `.find()` returns the server's own value, or `undefined` when the sent one
   isn't allowed.
7. The roll is already saved when the check refuses it. Check everything
   first; change last.
8. `form` holds only the last action's result. Separate keys let each message
   show beside its own field or button.
9. B is refused with the 409 message, because its hidden count says 2 and the
   server has 3. Without the check, B's roll is added on top of a list B never
   saw. On the level-up page, that would confirm the wrong level.
10. It visits the page again with a GET, because SvelteKit's code made the
    browser forget the POST. With JavaScript off, the browser can still resend
    the POST. The hidden `level` check refuses it, because the server has
    already moved on to the next level.
11. Without `use:enhance`, the browser loads a fresh page from the server, so
    every input starts empty. With it, the page stays and a failure leaves the
    inputs alone.
12. `<button type="button">`. Any other button inside a form submits it.
13. The outer function runs on click and returns the inner one. The inner
    function runs when the server has answered.
14. An import is read-only. Only the module that owns the `let` can reassign
    it, which is why `keepActiveSteps()` lives in the store.
15. Anything the page sends can be edited. The server works out HP itself,
    from the method and its own stub data, so a tampered page can't claim 12
    for the average.

</details>

---

## Glossary

| Term | Meaning |
|------|---------|
| **Server** | The program that answers requests, on a computer you control; `pnpm dev` during development |
| **Browser** | The player's Chrome or Safari; anything running there can be read and changed by the player |
| **Request** | One message from browser to server: a method, a URL and sometimes a body |
| **GET** | The request method for "show me a page"; runs `load` |
| **POST** | The request method for "change something"; runs a form action |
| **Module** | One `.ts` file; its `export`s are what other files can import |
| **Server-only module** | A module in a `server` folder (or named `*.server.ts`) that browser code is not allowed to import |
| **Module-level state** | A variable at the top of a module: one copy, shared by every visitor, lost on restart |
| **`name` attribute** | The label an input's value travels under when its form is sent |
| **Hidden input** | `<input type="hidden">`: a value the page sends that the player neither sees nor types |
| **Form action** | A server function that receives a form's POST; Visualforce's controller action |
| **Named action** | One of several actions on a page, picked with `action="?/name"` |
| **`async` / `await`** | Mark a function that waits; wait for work that takes time, such as reading a request |
| **`satisfies`** | TypeScript: check a value matches a type, but keep its exact type |
| **`FormData`** | The sent form; `.get(name)` returns text or `null` |
| **`null`** | JavaScript's "deliberately empty"; falsy |
| **`NaN`** | "Not a number": a failed conversion; every comparison with it is false |
| **`Number.isInteger()`** | True only for whole numbers; rules out `NaN` and decimals |
| **`\|\|`** | "Or": true when either side is true |
| **`fail(status, data)`** | Ends an action with a refusal; `data` reaches the page as `form` |
| **400 / 409** | HTTP status codes: bad request / conflict (the page is out of date) |
| **`form` prop** | What the last form action sent back, or `null` |
| **Stale page** | A page showing data that has changed on the server since it loaded |
| **Resubmission** | Sending the same POST again by reloading. SvelteKit prevents it while JavaScript is running |
| **`min` / `max`** | Limits on a number input. The browser checks them before it sends the form |
| **`.includes(x)`** | True when a list contains `x` |
| **`use:enhance`** | Sends a form in the background and updates the page in place, without a full reload |
| **Progressive enhancement** | Build the page to work as plain HTML, then let JavaScript make it smoother |
| **Callback** | A function you hand over for something else to run later |
| **`SubmitFunction`** | The type of the function `use:enhance` accepts: outer at submit, inner after the answer |
| **`result.type`** | How an action went: `"success"`, `"failure"`, `"redirect"` or `"error"` |

---

## Safe to hand off to AI next time

Adding a second form action that follows the first one's pattern, adding a
message under a field, attaching a finished callback to more forms, and the
delete-toy-then-commit routine. Keep for yourself: deciding what the server
must check, and trying every refusal by hand.

## Next up: Lesson 07

Stage 10: the **phone check**, the **level 1 to 9 rebuild test**,
screenshots and pain points, and where Roll back lives on the real site.
