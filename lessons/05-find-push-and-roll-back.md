# Lesson 05: Finding, adding and rolling back list items

**Dates:** 2026-12-17 to 2026-12-18
**Project context:** Ticket 12, *Character creation and level-up flow prototype*, stage 8 (sittings 8a, 8b and 8c)
**Branch:** `prototype/creation-flow` (throwaway; never merged into `main`)

## What you'll be able to do after this lesson

- Tell a **number** from a string, and model an **object that holds a list**.
- Look up one item with **`.find()`**, and handle the **`undefined`** it
  returns when nothing matches.
- Use **narrowing** (`{#if x}` in markup, `if (x)` in script) and **optional
  chaining** (`?.`) to avoid crashes.
- Keep a **typed list in `$state`** that starts empty, and grow it with
  **`.push()`**.
- Write a **ternary** (`a ? b : c`), compare with **`>`, `>=` and `<=`**, and
  write **named functions** with **`if / else`**.
- Hand a function to a button with **`onclick={fn}`**, and explain why
  `onclick={fn()}` breaks.
- Use **number inputs**, **boolean attributes** (`disabled`, `open`) and
  HTML's **`<details>`** for collapsible cards.
- **Change one field of an item** in a `$state` list, and **replace a whole
  list** with a filtered copy.
- Show **errors on the field**, only after the player has typed something.

## The big picture

Stage 8 built the **level-up hub**: one page that shows what the next level
brings, lets the player make its picks in cards, and stores each level as a
**Level step**. It took three sittings:

- **8a:** stub data for a level-1 Berserker's levels 2 to 4, and a page that
  shows what the next level brings.
- **8b:** the cards (Hit points, New features, the level's choice, Review)
  and Confirm, which adds a Level step.
- **8c:** **Roll back** and **"Use previous choices?"**.

```
/prototypes/level-up
        │
        ▼
+page.server.ts   load returns berserkerLevels, berserkerHitDie (12), berserkerHpAverage (7)
        │
        ▼
+page.svelte      $state:   levelSteps   = one { level, hp, choice, active } per level
                            hpMethod, rolledHp, choice, featuresAcknowledged, answeredPrevious
                  $derived: currentLevel = active steps counted
                            nextLevel    = the stub level after currentLevel (.find)
                            previousStep = an inactive step for that level (.find)
                            hpGained, hpDone, readyToConfirm, hpError

   {#if nextLevel}
     {#if previousStep && !answeredPrevious}
       "Use previous choices?"   Yes → pre-fill · No → delete inactive steps
     {:else}
       Hit points · New features · the choice · Review + Confirm
     {/if}
   {:else}
     no more levels
   {/if}

   Build list · Roll back (hidden at level 1) · state line
```

The list stores **what the player chose** at each level. The level itself is
**counted** from the list, never stored. That's ticket 06's write model in
miniature: store choices, compute everything else.

---

## Part 1: Toy 1, floors of a tower (8a)

As before, you learned the new syntax on a throwaway route,
`src/routes/toy/+page.svelte`, and deleted it before each sitting's commit.

```svelte
<script lang="ts">
  type Floor = { number: number; name: string; rooms: string[] };

  const floors: Floor[] = [
    { number: 1, name: "Entrance hall", rooms: ["Cloakroom", "Guard post"] },
    { number: 2, name: "Library", rooms: ["Reading room", "Map room", "Archive"] },
    { number: 3, name: "Observatory", rooms: ["Telescope"] },
  ];

  let currentFloor = $state(1);

  let nextFloor = $derived(
    floors.find((floor) => floor.number === currentFloor + 1),
  );
</script>

<p>You're on floor {currentFloor}.</p>

{#if nextFloor}
  <h2>Floor {nextFloor.number} brings: {nextFloor.name}</h2>
  <ul>
    {#each nextFloor.rooms as room (room)}
      <li>{room}</li>
    {/each}
  </ul>
  <button onclick={() => (currentFloor = currentFloor + 1)}>Go up</button>
{:else}
  <p>You're at the top.</p>
{/if}

<p>currentFloor = {currentFloor} · nextFloor found = {nextFloor !== undefined}</p>
```

### `number`

Until now every value was a `string` (text in quotes) or a `boolean`. `1` is a
**number**, and `"1"` is a string that happens to contain a digit. Strict
equal treats them as different: `1 === "1"` is `false`.

- With numbers, `+` adds: `1 + 1` is `2`.
- With strings, `+` joins: `"1" + 1` is `"11"`.

That's why types matter, and why form inputs, which hand you strings, need
care (see `type="number"` in Part 2).

### An object that holds a list

```ts
type Floor = { number: number; name: string; rooms: string[] };
```

One field, `rooms`, is itself an array. The Salesforce parallel is a parent
record with a related list:
`SELECT Name, (SELECT Name FROM Contacts) FROM Account`. Each Account arrives
with its own Contacts, and each Floor comes with its own rooms.
(`number: number` looks odd: the first is the field's name, the second its
type.)

`{#each nextFloor.rooms as room (room)}` loops over the list **inside** the
found object. Rooms are plain strings with no `id`, so each name is its own
key. That's fine while the names are unique.

### `.find()` and `undefined`

You know `.filter()` from lesson 04: it returns a **new array** of every
match. `.find()` takes the same kind of arrow function but returns **the
first matching item itself**. If nothing matches, it returns **`undefined`**,
JavaScript's "no value here".

| SOQL / Apex | JavaScript | You get back |
|---|---|---|
| `SELECT … WHERE Done = false` | `.filter((t) => !t.done)` | an array (maybe empty) |
| `SELECT … WHERE Number__c = 2 LIMIT 1` | `.find((f) => f.number === 2)` | one item, or `undefined` |

Apex throws "List has no rows for assignment" when a `LIMIT 1` query finds
nothing. JavaScript doesn't throw. It hands you `undefined`, and your code
must check for it.

### Narrowing with `{#if}`

TypeScript won't let you read `nextFloor.rooms` while `nextFloor` might be
`undefined`. Wrap the markup in `{#if nextFloor}`: `undefined` is falsy
(lesson 03), so the block only runs when a floor was found, and inside it
TypeScript knows the value exists. A check that rules out some types is
called **narrowing**.

### The experiments

| What you did | What happened | Why |
|---|---|---|
| Climbed to floor 3 | `nextFloor found = false`, and the `{:else}` showed | `.find()` looked for a floor numbered 4. None exists, so it returned `undefined` |
| Swapped `.find` for `.filter` | `Property 'number' does not exist on type 'Floor[]'` | `.filter` returns a **list**. The `[]` in the type is the clue: only each *item* has a `.number`, so you'd need `nextFloors[0]` |
| (Hidden trap in that swap) | `{#if nextFloors}` would always be true | **An empty array `[]` is truthy.** With a list, ask `nextFloors.length > 0`, like Apex's `!list.isEmpty()` |
| Removed the `{#if}` guard | TypeScript: *'nextFloor' is possibly 'undefined'*. Going past floor 3: a 500 error page | See below |

### One bug, seen twice: TypeError and the 500 page

- **Before running**, TypeScript warned that the line *will* break one day.
  TypeScript only checks code. The dev server strips the types out and runs
  the code anyway.
- **While running**, the page tried to read `undefined.number`, and
  JavaScript threw `TypeError: Cannot read properties of undefined`. That's
  Apex's "Attempt to de-reference a null object" under another name.
  SvelteKit caught the crash and showed its error page. **500** is the HTTP
  status code (the three-digit result every web request gets back) for
  "something went wrong on our side", the same family as 404 "not found".

**When you see "possibly undefined", treat it as a crash you haven't hit
yet.**

---

## Part 2: The level-up page (8a)

### Stub data and `load`

`src/lib/stub-levels.ts` holds the Berserker's real levels 1 to 4 from the
A5E pack files, shaped by an exported `ClassLevel` type. The route
`src/routes/prototypes/level-up/` has a `+page.server.ts` whose `load` returns
the data, the same pattern as lesson 01.

### Implicit return of an object: `() => ({ ... })`

Lesson 04 said an arrow without braces returns its value. But an object also
starts with `{`, and JavaScript reads a brace straight after `=>` as the start
of a function body. Brackets around the object say "this is a value":

```ts
export const load: PageServerLoad = () => ({ berserkerLevels, berserkerHitDie, berserkerHpAverage });
```

`{ berserkerLevels }` is short for `{ berserkerLevels: berserkerLevels }`: a
field named after the variable that fills it.

### Optional chaining: `?.`

In the state line you wrote `{nextLevel?.level}`. **`?.` is optional
chaining**: if the left side is `undefined` (or `null`), stop and give back
`undefined` instead of crashing.

| You write | `nextLevel` is a level | `nextLevel` is `undefined` |
|---|---|---|
| `nextLevel.level` | `2` | **crash** (the 500 above) |
| `nextLevel?.level` | `2` | `undefined`, no crash |

Apex has the same operator: the **safe navigation operator**, `acct?.Name`.
Svelte shows `undefined` as nothing at all, so add a fallback in a state line:
`{nextLevel?.level || "-"}`.

### Mistakes

| Bug | What it did | Fix |
|---|---|---|
| `"Ability Score Increse"` | A typo inside a string. No checker reads string contents | Read the screen (lesson 04's habit) |
| Level 4 features `["Ability Score Increase", "Feat"]` | Read as "an ASI **and** a feat". A5E gives one **or** the other | One entry, `"Ability Score Increase or Feat"`, then a choice card in 8b |

---

## Part 3: Toy 2, banking treasure (8b)

8b's page has to **remember** each level-up. The toy banks treasure after each
room of a dungeon: take the standard 3 gold or roll a d6 and type the result,
the same shape as "take the average or type your roll".

```svelte
<script lang="ts">
  type Haul = { room: number; gold: number };

  let hauls: Haul[] = $state([]);
  let method = $state("");
  let rolled = $state(0);

  let gold = $derived(method === "standard" ? 3 : rolled);
  let ready = $derived(gold >= 1 && gold <= 6);

  function bank() {
    hauls.push({ room: hauls.length + 1, gold: gold });
    method = "";
    rolled = 0;
  }
</script>

<fieldset>
  <legend>Gold</legend>
  <label>
    <input type="radio" name="method" value="standard" bind:group={method} />
    Take the standard 3
  </label>
  <label>
    <input type="radio" name="method" value="rolled" bind:group={method} />
    I rolled a d6
  </label>
  {#if method === "rolled"}
    <label>
      Roll: <input type="number" min="1" max="6" bind:value={rolled} />
    </label>
  {/if}
</fieldset>
<button onclick={bank} disabled={!ready}>Bank {gold} gold</button>

<h2>Hauls ({hauls.length})</h2>
<ul>
  {#each hauls as haul (haul.room)}
    <li>Room {haul.room}: {haul.gold} gold</li>
  {/each}
</ul>
```

### A typed empty list in `$state`

```ts
let hauls: Haul[] = $state([]);
```

An empty `[]` tells TypeScript nothing about what will go in. The `: Haul[]`
label does. This is Apex's `List<Haul> hauls = new List<Haul>();`.

### The ternary: `condition ? a : b`

An if/else that produces a value: "if the condition is true, `a`, otherwise
`b`". Apex has the same operator with the same syntax.

### `>`, `>=` and `<=`

"Greater than", "at least" and "at most", as in SOQL `WHERE Amount >= 100`.
Join two with `&&` for a range: `gold >= 1 && gold <= 6`.

### Named functions and `.push()`

`function bank() { ... }` is an Apex `void` method: a name, a body in braces,
lines run top to bottom. When something takes several steps, give it a name.

**`.push()`** adds an item to the end of a list, like Apex's `list.add()`.
Because `hauls` is `$state`, Svelte notices and updates `hauls.length` and the
`{#each}`. `room: hauls.length + 1` numbers each haul from the list's length.

### `onclick={bank}`, never `onclick={bank()}`

- `onclick={bank}` hands the button **the function itself**, to run later on
  a click.
- `onclick={bank()}` **runs it now**, while the page is drawing, and hands the
  button whatever it returned.

Think of giving someone your phone number versus phoning them right now.

### Number inputs, `min`/`max`, and boolean attributes

- **`type="number"` with `bind:value`**: inputs normally hand you text
  (`"4"`). With `type="number"`, Svelte converts it to a number (`4`).
- **`min` and `max` are hints, not rules.** They limit the arrows, but the box
  happily accepts a typed `9`.
- **`disabled={!ready}`**: an attribute whose value comes from code.
  `disabled` is a **boolean attribute**: being there means on, being absent
  means off, and it takes no value. Svelte adds or removes it for you.

### The experiments

| What you did | What happened | Why |
|---|---|---|
| `onclick={bank()}` | *Type 'void' is not assignable*, and an error on the page | `void` means "returns nothing", as in Apex. `bank` ran during drawing and changed state, which Svelte forbids: a change during drawing would trigger another draw, forever |
| Typed `9` | The box accepted it, but the button stayed disabled | `ready` did the guarding, not `max`. And a disabled button is a convenience, not a rule: anyone can re-enable it in the browser's developer tools, which is why ticket 08 put one checker on the server |
| Typed `4`, switched to standard | `rolled` still held 4, but the bank gave 3 | Hiding isn't clearing (lesson 03), but the ternary ignored it. Then `bank`'s last lines reset the inputs. **Clearing is something you write explicitly** |

### `<details>` and `<summary>`

Stage 7 asked for collapsible sections, several open at once. HTML has an
element that does exactly that, with no state at all:

```svelte
<details open>
  <summary>Hauls so far</summary>
  <p>Anything here shows and hides when you click the summary.</p>
</details>
```

`<summary>` is the heading that stays visible. `open` is another boolean
attribute: with it the section starts open, without it closed.

---

## Part 4: The level-up hub (8b)

### The Level step list replaces the level's state

```ts
type LevelStep = { level: number; hp: number; choice: string; active: boolean };

let levelSteps: LevelStep[] = $state([
  { level: 1, hp: 12, choice: "", active: true },
]);

let currentLevel = $derived(levelSteps.filter((step) => step.active).length);
```

`currentLevel` stopped being `$state`. It's a formula now, so the 8a
"Pretend I leveled up" button had to go. Svelte can briefly overwrite a
derived value, but the next change to `levelSteps` recomputes it, and the
design says the level is counted, never set. A step's `hp` is just the die
result. The real site adds the Constitution modifier, because that's derived
too.

### The rest of the script, toy line by real line

| Toy | Real |
|---|---|
| `let gold = $derived(method === "standard" ? 3 : rolled);` | `let hpGained = $derived(hpMethod === "average" ? data.berserkerHpAverage : rolledHp);` |
| `let ready = $derived(gold >= 1 && gold <= 6);` | `let hpDone = $derived(hpGained >= 1 && hpGained <= data.berserkerHitDie);` |
| `hauls.push({ room: hauls.length + 1, gold: gold });` | `levelSteps.push({ level: currentLevel + 1, hp: hpGained, choice: choice, active: true });` |

- **The pushed object must match `LevelStep`**: all four fields, spelled the
  same. TypeScript checks it against the type.
- **`level: currentLevel + 1`, not `nextLevel.level`.** Inside a script
  function, TypeScript can't see the markup's `{#if nextLevel}`, so
  `nextLevel` is "possibly undefined" there. `currentLevel + 1` is always a
  number.
- **The clearing lines matter more than in the toy.** Without them, level 3's
  Archetype card would open with level 2's tradition still in `choice`.

### The cards

Each card is a `<details open class="card">`, green with `class:done={...}`,
with the word `(done)` in its summary: colour **and** words, never colour
alone. The choice card is Variant C's heritage radios with an
`{#each nextLevel.options as option (option)}`.

- **`max={data.berserkerHitDie}`**: an attribute set from code, so changing
  the stub changes the box.
- **`<section>`** for the Review: HTML's plain "a group of related content".
  The review is always visible, so there's nothing to collapse.
- **`<h3>` and the heading outline.** Headings nest like an outline: the
  review sits under the level's `<h2>`, so it gets an `<h3>`. Screen readers
  use this outline to move around a page.
- **Each-block names are local.** The Build list and another list can both
  call their item `step`: the name only exists inside its own `{#each}`, like
  the loop variable in an Apex `for (LevelStep step : steps)`.

### Mistakes

| Bug | What it did | Fix |
|---|---|---|
| Level 1 `options: [""]` | A list with **one** item, an empty string: one blank radio button | `options: []`, an empty list |
| No `<style>` block | Nothing turned green, and the checker reported 0 errors | Copy `.card` and `.done` from `VariantC.svelte`: scoped CSS doesn't cross components (lesson 04) |
| `class:done={true}` | Always on, so the directive did nothing | A class that's always there goes in the class list: `class="card done"`. `class:` is for a class that switches |
| More string typos (`"Inscrease"`, `"Feats"`) | Wrong words on screen | Read the screen |

### The experiments changed the rules

Ticket 08 (ADR 0004) had said a level-up may be confirmed with **Picks owed**.
Trying it at level 3 with no Archetype changed your mind:

1. **Confirm needs every choice the level brings.** A level is complete or it
   isn't. Picks owed now come only from later changes (a correction that adds
   an entitlement, or a re-seed), made on a separate edit screen. This amends
   ADR 0004.
2. **All green = ready.** New features has nothing to pick, so it got an
   **Acknowledged** tick that turns it green. One derived value gates Confirm:

   ```ts
   let readyToConfirm = $derived(hpDone && featuresAcknowledged && choice !== "");
   ```

3. **Errors appear on the field.** A greyed-out Confirm didn't say why. An
   out-of-range roll now turns the box red with a message:

   ```ts
   let hpError = $derived(hpMethod === "rolled" && rolledHp !== 0 && !hpDone);
   ```

   Read it as "rolled is picked, **and** something has been typed, **and**
   it's out of range". `rolledHp` starts at `0`, so without the middle part
   the box would turn red the moment you picked "I rolled". **Don't show an
   error before the player has done anything.**

   The `<p class="error">` goes **after** the `</label>`, not inside it: a
   `<label>` may only hold short inline content, and browsers quietly
   rearrange a `<p>` inside one (lesson 01's nesting surprise).
4. **Order:** Hit points, then New features, then the choice. All cards start
   open.
5. **The review should show Max HP before → after** (e.g. 12 → 19). Recorded
   for the real build, where `evaluate` computes it.
6. **Feature details on Cmd/Ctrl + hover**, like Obsidian's page preview, with
   a tap on touch screens. Passed to ticket 13.

The Picks owed list came off the page: a level-up can no longer create any,
so it would sit at 0 forever (lesson 04's leftover rule). The review's
`{choice || "owed"}` became `{choice || "not picked yet"}`, because "owed" now
means something else in the glossary, and words on screen should match it.

---

## Part 5: Toy 3, a playlist (8c)

**Roll back** makes the top Level step inactive. On the next level-up, if an
inactive step exists for that level, the page asks **"Use previous
choices?"**: Yes pre-fills its picks, No deletes it and every inactive step
above it (ticket 06). That needs four new pieces.

```svelte
<script lang="ts">
  type Track = { n: number; title: string; on: boolean };

  let tracks: Track[] = $state([
    { n: 1, title: "Intro", on: true },
    { n: 2, title: "Verse", on: true },
    { n: 3, title: "Chorus", on: true },
  ]);

  let count = $derived(tracks.filter((t) => t.on).length);

  function turnOffTop() {
    const top = tracks.find((t) => t.n === count);
    if (top) {
      top.on = false;
    }
  }

  function addNext() {
    const old = tracks.find((t) => t.n === count + 1);
    if (old) {
      old.on = true;
    } else {
      tracks.push({ n: count + 1, title: "New", on: true });
    }
  }

  function dropOff() {
    tracks = tracks.filter((t) => t.on);
  }
</script>

<button onclick={turnOffTop} disabled={count === 0}>Turn off top</button>
<button onclick={addNext}>Add next</button>
<button onclick={dropOff}>Drop the off ones</button>

<ul>
  {#each tracks as t (t.n)}
    <li class:off={!t.on}>{t.n}. {t.title} · on = {t.on}</li>
  {/each}
</ul>
```

### `const`

`const top = ...` declares a name that can never be given a new value: Apex's
`final`. You saw it in Toy 1's `const floors`. Use `const` for a local you set
once inside a function. Keep `let` for `$state` and `$derived`.

### Changing one field: references and deep reactivity

`.find()` doesn't hand you a copy. It returns a **reference**: a pointer to
the same object that sits in the list. Apex works the same way: in
`for (Account a : accts) { a.Name = 'X'; }`, you change the records inside
`accts`.

Svelte 5's `$state` is **deeply reactive**: it watches the list and every
field of every object in it. So `top.on = false` redraws the item and
recomputes `count`, with no reassignment. In LWC you'd often write
`this.tracks = [...this.tracks]` before the template noticed.

### `if (x)`: narrowing in script

The same idea as `{#if nextFloor}`, written in a function. Inside the braces,
TypeScript knows `top` is a real `Track`. Without the check, `top.on` gets
*'top' is possibly 'undefined'*.

### `if / else`

Exactly Apex's syntax. In `addNext`: revive the old track if there is one,
otherwise push a new one.

### Replacing a list: `tracks = tracks.filter(...)`

`.filter()` never changes the original. It builds a **new** list of the
keepers, and you assign it back. Apex parallel: you can't remove items from a
list while a `for` loop walks it ("Cannot modify a collection while it is
being iterated"), so you build a new list and reassign.

### The experiments

| What you did | What happened | Why |
|---|---|---|
| Turned off the top twice, then Add next | 3 and 2 struck out, `count` 1. Track 2 came back **with its title** | `addNext` found the old object and turned it on: this is **Yes** |
| Turned off two, Drop, then Add next | They vanished. A new track was pushed, with no title shown | `.filter()` built a list without them, so `.find()` found nothing and the `else` pushed: this is **No**. The missing title was a typo, `totle: "New"`. `svelte-check` caught it: *Did you mean to write 'title'?* |
| Removed `if (top)` | *'top' is possibly 'undefined'* | You can't touch a maybe-`undefined` value until you've checked it |
| Why does Drop never check numbers? | Off tracks always sit on top | Only the track at `count`, the highest one on, is ever turned off |

---

## Part 6: Roll back and "Use previous choices?" (8c)

### Step 1: Roll back

```ts
let previousStep = $derived(
  levelSteps.find((step) => step.level === currentLevel + 1 && !step.active),
);

function clearInputs() {
  hpMethod = "";
  rolledHp = 0;
  choice = "";
  featuresAcknowledged = false;
  answeredPrevious = false;
}

function confirmLevel() {
  if (previousStep) {
    previousStep.hp = hpGained;
    previousStep.choice = choice;
    previousStep.active = true;
  } else {
    levelSteps.push({ level: currentLevel + 1, hp: hpGained, choice: choice, active: true });
  }
  clearInputs();
}

function rollBack() {
  const top = levelSteps.find((step) => step.level === currentLevel);
  if (top) {
    top.active = false;
  }
  clearInputs();
}
```

- **`previousStep` is `$derived`, not a `const`**, because Confirm and the
  markup both need it, and it must follow `levelSteps`. `!step.active` is
  always true here (Toy 3's last experiment), but it tells a reader what's
  meant.
- **`clearInputs()` is a helper.** Confirm and Roll back both empty the cards,
  so the reset lives in one place: Apex's private helper method. Inside a
  function you **call** it with brackets, `clearInputs();`: "run it now". In
  `onclick={confirmLevel}` you leave them off: "run it later".
- **Why Confirm can't always push.** The old step would still be in the list,
  and a second one would make two items with the same `level`. The Build
  list's `{#each levelSteps as step (step.level)}` uses `step.level` as each
  row's unique key, so Svelte would stop with a duplicate-key error.
- **`previousStep.active = true`** changes a field of an object that lives in
  `$state`, so the page updates, just like the toy's `old.on = true`.

The Roll back button sits after the Build list. You chose to **hide** it at
level 1 rather than grey it out: level 1 is creation (Build step 0), which is
edited but never rolled back, and a greyed-out button doesn't say why.

```svelte
{#if currentLevel !== 1}
  <button onclick={rollBack}>Roll back level {currentLevel}</button>
{/if}
```

### Step 2: the question card

```ts
let answeredPrevious = $state(false);

function usePreviousYes() {
  if (previousStep) {
    hpMethod = "rolled";
    rolledHp = previousStep.hp;
    choice = previousStep.choice;
    featuresAcknowledged = true;
  }
  answeredPrevious = true;
}

function usePreviousNo() {
  levelSteps = levelSteps.filter((step) => step.active);
}
```

```svelte
{#if previousStep && !answeredPrevious}
  <section class="card">
    <h3>Use previous choices?</h3>
    <p>
      You rolled back level {nextLevel.level}. Last time you took +{previousStep.hp}
      HP and {nextLevel.choiceName}: {previousStep.choice}.
    </p>
    <button onclick={usePreviousYes}>Yes, pre-fill them</button>
    <button onclick={usePreviousNo}>No, start fresh</button>
  </section>
{:else}
  <!-- the four cards from 8b, unchanged -->
{/if}
```

- **`answeredPrevious`** is needed because after Yes the old step stays
  inactive until Confirm, so `previousStep` still exists. The flag hides the
  question. `clearInputs` resets it, so every level asks afresh.
- **Yes copies into the inputs**, not into the step. The cards are bound to
  the inputs, so the player sees the old picks and can change any of them.
  Confirm writes them back.
- **No is one line**: every inactive step sits above the active ones, so
  "keep the active steps" deletes that step and everything inactive above it.
  Once they're gone, `previousStep` is `undefined` and the card disappears by
  itself.
- **`&&` narrows.** JavaScript reads left to right and stops early when the
  left side is `undefined`, so inside the block TypeScript knows
  `previousStep` exists, and `{previousStep.hp}` needs no `?.`.
- **The question comes before the cards**, so Yes can't overwrite work in
  progress.

### Reading a re-indented diff: `git diff -w`

Wrapping the four cards in `{:else}` moved every line in one level, so plain
`git diff` showed them as deleted and rewritten. `git diff -w` ignores
whitespace and shows only the real changes. Use it whenever you wrap existing
markup in a new block.

### The experiments and findings

These are recorded on ticket 12 (2026-12-18).

1. **Ticket 06's design works as written.** Roll back 4 → 3 and Yes with a
   changed pick updated level 4 in place. No deleted level 4. Roll back
   4 → 2, Yes at 3, No at 4 worked. Roll back 4 → 2 and No at 3 deleted
   levels 3 **and** 4.
2. **The wording is clear**: "Use previous choices?", a summary line, and two
   buttons.
3. **Yes also ticks Acknowledged**: the features haven't changed since they
   were last acknowledged.
4. **Store how HP was gained.** A step stores only the number, so Yes
   pre-fills "I rolled" even when the player took the average. The real Level
   step should record the method (average or rolled) with the value.
5. **Not tested:** a kept pick that is now illegal should show unselected,
   with its reason (ticket 08). The stub has no rules to make one illegal.
6. **Where Roll back lives** on the real site (the level-up page, the Sheet's
   build history, or the edit screen) is decided at stage 10.

---

## Key takeaways

1. **`.find()` is `LIMIT 1`**, but it returns `undefined` instead of
   throwing. Check it before you use it.
2. **"Possibly undefined" is a crash you haven't hit yet.** Narrow with
   `{#if x}`, `if (x)` or `&&`, or step around it with `?.`.
3. **An empty array is truthy.** Ask `.length > 0`.
4. **Store choices, count the rest.** The level is `.filter(...).length` over
   the Level steps, never a stored number.
5. **`onclick={fn}` hands over the function; `fn()` runs it.** Never
   `onclick={fn()}`.
6. **`min`, `max` and `disabled` are conveniences, not rules.** The real
   check belongs on the server.
7. **`.find()` returns a reference, and `$state` is deep.** Change a field
   and the page follows. To remove items, build a new list with `.filter()`
   and assign it back.
8. **Errors go on the field, and only after input.** Colour plus words.

---

## Check yourself

1. What does `[5, 8, 12].find((n) => n > 6)` give? And
   `[5, 8, 12].find((n) => n > 20)`?
2. Why is `{#if []}` true, and how do you ask "did anything match?" with
   `.filter()`?
3. What's the difference between `nextLevel.level` and `nextLevel?.level`
   when `nextLevel` is `undefined`?
4. Write `() => { return { a: 1 }; }` as an arrow with no braces.
5. What does `"1" + 1` give, and why does `type="number"` matter?
6. Your button has `onclick={save()}`. What goes wrong?
7. The roll box has `max="12"`, but a player typed 15. What stopped Confirm?
8. Why did `hpError` need `rolledHp !== 0`?
9. `const top = levelSteps.find(...)`, then `top.active = false`. Why does
   the page update, with no assignment to `levelSteps`?
10. Why can't Confirm always `push` after a roll back?
11. Why is `usePreviousNo` allowed to keep only the active steps, without
    checking levels?
12. Where do you call a function with brackets, and where without?

<details>
<summary>Answers</summary>

1. `8` (the first match, not every match). `undefined`.
2. An empty array isn't on the falsy list (`false`, `""`, `0`, `null`,
   `undefined`). Ask `list.length > 0`.
3. `nextLevel.level` crashes with a TypeError; `nextLevel?.level` gives
   `undefined`.
4. `() => ({ a: 1 })`. The brackets stop JavaScript reading the brace as a
   function body.
5. `"11"`: with a string, `+` joins. `type="number"` with `bind:value` gives
   you a number, so `+` adds.
6. `save` runs while the page is drawing, and the button gets its result
   (nothing, `void`) instead of a function. If `save` changes state, Svelte
   stops with an error.
7. `hpDone`'s range check, through `readyToConfirm`. `max` only limits the
   arrows.
8. `rolledHp` starts at `0`, which is out of range, so the box would turn red
   the moment "I rolled" was picked, before any typing.
9. `.find()` returned a reference to the object inside the list, and `$state`
   is deeply reactive, so changing its field is a change to the list.
10. The inactive step would still be there, so two items would share a
    `level`, and the `{#each}` key `(step.level)` must be unique.
11. Roll back only ever deactivates the top active step, so every inactive
    step sits above the active ones.
12. With brackets when you mean "run it now", e.g. `clearInputs();` inside
    another function. Without when you hand it over to run later, e.g.
    `onclick={rollBack}`.

</details>

---

## Glossary

| Term | Meaning |
|------|---------|
| **Number** | A numeric value (`1`), different from a string containing a digit (`"1"`) |
| **`.find()`** | Returns the first item for which a function returns `true`, or `undefined`; like SOQL `LIMIT 1` |
| **`undefined`** | JavaScript's "no value here"; falsy |
| **Narrowing** | A check (`{#if x}`, `if (x)`, `x &&`) after which TypeScript knows a value's type more precisely |
| **Optional chaining (`?.`)** | Stops and gives `undefined` instead of crashing when the left side is missing; Apex's safe navigation operator |
| **TypeError** | The runtime error for using a value the wrong way, such as reading a field of `undefined` |
| **HTTP status code** | The three-digit result of a web request: 200 OK, 404 not found, 500 server error |
| **Truthy / falsy** | Whether a value counts as true or false in a condition. `[]` is truthy |
| **Ternary** | `condition ? a : b`, an if/else that produces a value |
| **Named function** | `function name() { ... }`, several lines with a name; an Apex method |
| **`.push()`** | Adds an item to the end of a list; Apex's `list.add()` |
| **`void`** | "Returns nothing" |
| **Boolean attribute** | An HTML attribute that is on when present and off when absent: `disabled`, `open` |
| **`<details>` / `<summary>`** | HTML's built-in collapsible section and its always-visible heading |
| **`<section>`** | HTML's plain group of related content |
| **Heading outline** | The nesting of `<h1>`–`<h6>`, which screen readers use to navigate |
| **`const`** | A name that can't be reassigned; Apex's `final` |
| **Reference** | A pointer to an object, not a copy; changing it changes the original |
| **Deep reactivity** | `$state` watching every field of every object it holds |
| **Level step** | One level of a Character's Build: its HP, its pick, and whether it is active (ticket 06) |
| **Roll back** | Making the top active Level step inactive |
| **Use previous choices?** | The question asked when re-levelling over an inactive step: Yes pre-fills, No deletes |
| **Picks owed** | Choices a Character is entitled to but hasn't made; since 8b, only from later changes, made on the edit screen |

---

## Safe to hand off to AI next time

Copying a style block between components, renaming names when a toy pattern
is reused, extracting repeated reset lines into a helper function, and the
delete-toy-then-commit routine.

## Next up: Lesson 06

Stage 9, **form actions and an in-memory store**: the picks leave the browser
and are saved on the server, so they survive a reload, and the server, not a
disabled button, decides whether a level can be confirmed.
