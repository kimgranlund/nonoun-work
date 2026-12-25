# Manifest and registry

Spec 5. Extracted on 2026-11-13 from the nine manifests the spike wrote, and accepted the same day.

A manifest is the source of one component's contract (D13), and the parts record it names is the source of its structure (D123). This spec says what a manifest holds, which rules tie it to the component's code, and what the generated registry carries. Terms such as component, part, state and behaviour are defined in the [vocabulary](vocabulary.md).

The shape is in `references/manifest.schema.json`, a JSON Schema that carries a description of every field. The shape of a parts record is `ui-anatomy`'s: `scripts/peers/ui-anatomy/references/parts-record.schema.json`, with its fields explained in `structure.md` beside it. This spec repeats neither. `node scripts/manifests.mjs` checks every manifest and writes the registry; with `--check` it writes nothing and fails on a broken rule or a stale registry.

A project that shows its components in a guide can hold those examples to the manifests with an optional [component sheet](component-sheet.md). It adds no field here.

## What a manifest holds

One file per component, `kit/components/<id>/<id>.manifest.json`, with `<id>.parts.json` beside it. The manifest's fields fall into six groups, in reading order.

| Group | Fields | A reader uses it to |
|---|---|---|
| Identity | `id`, `kind`, `family`, `stratum` | find the component and place it |
| Intent | `summary` | decide whether it is the one they need |
| Contract | `record`, `attributes`, `resets`, `interaction`, `parts`, `tokens`, `behaviours`, `keys`, `events`, `messages` | use it, and generate from it |
| Relations | `family`, `uses`, `writes` | know what else comes with it and what touches what |
| Guidance | `guidance`, `notYet` | avoid the known mistakes and the known gaps |
| Provenance | `pattern`, `schema`, `targets` | see what it follows and what is built |

Three relations exist, and each permits only what its definition says.

- **`family`** is the id of the component that leads the pattern: `tabs` for the four tabs components, `menu-button` for the three of the menu button. A component alone is its own family. Components of one family are installed together.
- **`uses`** names a component outside the family that the author's markup needs with this one. A menu button uses a button.
- **`writes`** names the attributes this component writes on another component's root, by that component's id. It also lists what the component writes on its own root beyond its role, its tabindex and the attributes of its states.

## What the parts record holds

Everything about structure: the element, owner, role, name, content and place of each part, which part takes focus, a label and the form value, and each state the markup shows, with the part and the selector that show it. No fact is in both files.

- **`interaction`** in the manifest lists the states a pointer or the keyboard brings about, the group interaction of the state matrix. No attribute shows them, so they are no part of the structure.
- **`parts`** in the manifest has the same names as the record and holds only what a recipe and a reader need: `material` and `note`.
- **`roleBy`** marks a role in the record that does not come with the element: the class gives it later (`class`), or the author does (`author`). `<id>.props.js` and the registry leave that role out.
- **A state that is not in the state matrix** may be in the record when a part or a relation exists only while it holds, such as `submit` of the button. It is not painted.

Scripts read both files through `readManifest` or `readManifests` of `scripts/manifests.mjs`, which join them (`scripts/structure.mjs`).

`node scripts/check-structure.mjs <project>` compares every component on a page with its record, in the browser. The pages and the known differences, each with its reason, are in `scripts/structure-pages.mjs`.

## A kit from before the records

A manifest with `"schema": 1` holds the structure itself. `node scripts/manifests.mjs` then stops with one message. `node scripts/move-structure.mjs` prints what would move, and with `--write` it writes the records and the shorter manifests, all of them or none.

| Manifest, schema 1 | Now |
|---|---|
| `role` | `role` of the part `root` |
| `focus` | `own` or `roving`: `focus` is `root`. `none`: `focus` names other parts or is `null`. `own` has `attrs.tabindex` on `root`, `roving` has not |
| `tabindex` | `attrs.tabindex` of `root`, with the owner `component` |
| `formAssociated` | `true`: `form` is `root`. `false`: it names another part or is `null` |
| `element` of a recipe | `element` of `root`. A component's root is `ui-<id>` |
| `states` | Group interaction: `interaction` in the manifest. The others: `states`, with a part and a source |
| `parts.*.kind` | `author`: `owner` is `page`. `element`: `owner` is `component`. `pseudo`: `element` starts with `::` |
| `parts.*.tag`, `parts.*.pseudo` | `element` |
| `parts.*.at`, `parts.*.lazy` | The same name |
| `parts.*.attrs` | `attrs`, but `role` goes to `role` |
| `parts.*.when` | `when`, a state. "type is submit" becomes the state `submit` with the source `[type=submit]` |

What the old manifest never said is `?` in the record, and the command lists it. The checks accept a `?`; the comparison with a page leaves it out. A project's own copy of `examples/component-sheet.mjs` read the older manifests: copy it again.

## Rules for a manifest

| # | Rule | Basis | Check |
|---|---|---|---|
| H1 | A manifest's `id` shall be the name of its folder and of its file. | D48; ids are stable | `scripts/manifests.mjs` |
| H2 | A manifest shall be valid against `references/manifest.schema.json`. The schema shall allow no field it does not describe, and shall declare every closed set once. | D13; context-system: every closed set is declared once in a schema | The checker, with a negative control per kind of violation |
| H3 | A `tabindex` on the root in the record shall be a whole number, and only a root named by `focus` shall have one. | D74: the recipe lint asks for a focus ring from `focus` | The checker |
| H4 | Every entry of `interaction` shall be a state of that group in the state matrix, and no state of that group shall be in the record. A state of the record shall be in the state matrix, or be named by a `when` there. A state an attribute sets shall be in one of the two. | D9, D26 | The checker |
| H5 | An attribute of type `enum` shall have `values` and a `default` that is one of them. No other type shall have `values`. | E7 | The checker |
| H6 | `resets` shall name attributes of the component, and only a form-associated component shall have any. | F6 | The checker |
| H7 | Every entry of `tokens` shall start with `--<id>-`, and the list shall be exactly the public tokens the recipe reads. | D10, D13 | The checker for the prefix; the recipe lint for the match |
| H8 | Every entry of `behaviours` shall be a file in `kit/behaviours`, and the list shall be exactly the behaviours the class imports and mounts. | B5 | The checker for the file; the test of B5 for the match |
| H9 | The manifest and the record shall name the same parts. A part the component creates shall have one tag and stand at the start or the end. `roleBy` shall be on the root or on a part the component creates, with a role in the record. | D40, D41, D57 | The checker |
| H10 | `family` shall be the id of a component whose own family is itself. `uses` shall name components outside the family. Each key of `writes` shall be the component itself, a member of its family, or a component it uses. | D65, D66, D67 | The checker |
| H11 | A target marked `built` shall have its files. For the Web Components target those are the five files of D48, or for a style-only recipe its recipe and its manifest. The parts record is asked for by H16. | D48; a status states evidence | The checker |
| H15 | The record of a manifest of kind `recipe` shall name one native element as its root, and the manifest shall have no tabindex, no behaviour, no form association and no attribute other than a variant. The root of a component shall be `ui-<id>`. | D91, D93: a style-only recipe has no script | The checker |
| H16 | `record` shall be `<id>.parts.json`, in the same folder, and that file shall be a sound parts record. | D123 | The checker |

A kit made by `create-kit.mjs` has one target, named in `kit/kit.json`. There H8, H11 and X10 ask for the files of that target only (a style-only recipe has its files in every target), the registry and `kit/styles/kit.css` name that target's files, and H10 accepts a used component listed under `notCopied`. The manifests are copied unchanged, so their `targets` still say what the library has. `scripts/verify-kit.py commands` holds this.

A status is `planned` or `built`. `built` is a claim about evidence: the files exist and the target's tests pass. The checker holds the first half; the test suites hold the second.

## The registry

`kit/registry.json` is generated from the manifests and never edited. It is what a consumer, or the skill that copies a component into a project, reads first.

| # | Rule | Basis | Check |
|---|---|---|---|
| H12 | The registry shall be exactly what `scripts/manifests.mjs` generates from the manifests and their records. | One home per fact | `node scripts/manifests.mjs --check`, and a test that edits the registry and expects a failure |
| H13 | The registry shall have one entry per manifest and none without one. An entry shall keep `kind`, `family` and `stratum` unchanged, give the root's role and how it takes focus (`own`, `roving` or `none`) from the record, carry the summary and the path of the manifest, and name only files that exist. The registry shall say that it is generated. | context-system: a registry keeps every field consumers route by | A test, and context-system's `check_registry.py` with a negative control |
| H14 | An entry shall list, under `with`, the other members of the component's family and then what it uses; under `writtenBy`, each component that writes an attribute on it, with the attributes; and under `modules`, every module its defining module loads, however indirectly. | D3: a component is copied in with everything it needs | Test |

`with`, `writtenBy` and `modules` are derived, which is why no manifest states them. A manifest used to say in prose who writes its attributes; that is now the other side of a `writes`, computed once.

## What the manifest generates and what is held against it

| From the manifest and its record | Produced or checked | By |
|---|---|---|
| `attributes`, `resets`, and the root and created parts of the record | `<id>.props.js`, generated | `scripts/props.mjs` |
| `tokens`, and `focus` of the record | Held against the recipe | `scripts/lint-recipes.mjs` |
| `behaviours`, `interaction`, and `states` of the record | Held against the class | `kit/components/components.test.js` |
| Identity, relations, `targets` | `kit/registry.json`, generated | `scripts/manifests.mjs` |
| Every field of the record | Held against the rendered component | `scripts/check-structure.mjs` with a browser |

## Decisions this spec introduced

The spike's manifests grew field by field. Extracting the schema meant settling five things, first listed here as W1 to W5. All five were confirmed on 2026-11-13 and are recorded in [decisions.md](../decisions.md).

| # | Decision | Why |
|---|---|---|
| D80 | A manifest is JSON held to a JSON Schema, `references/manifest.schema.json`, and names the version of that schema it is written to. The schema allows no unknown field. | context-system: prefer JSON with a schema as the source; every tool and agent reads it with no build. A closed schema is what turns a mistyped field into an error. |
| D81 | `family` is one id, not a list of members repeated in every member. The members, what a component comes `with` and who writes its attributes are derived in the registry. `uses` and `writes` are the only other relations. | One home per fact. The list of four tabs components was written in four manifests. |
| D82 | `focus` is required and is one of `own`, `roving` and `none`. Since D123 it is read from the record. | The recipe lint and the registry both route by it, and it could not be read from `tabindex` alone. |
| D83 | A target's status is `planned` or `built`, and `built` needs the target's files. `in progress` is gone. | A status that states no evidence cannot be checked. |
| D84 | The registry is `kit/registry.json`, generated, with one entry per component: the routing fields, the summary, the tag, the files and every module the component loads. | D3: the skill copies a component into a project, and has to know what to copy without reading source. |

## Open

- **The other three targets.** `built` has files for the Web Components target only. Each other target gets its list when its first component exists.
- **Relief and face** are free text in a part's material, because ui-materials owns those sets and the kit has no copy of them to check against.
- **The per-target selector mapping and the icon contract** are the rest of step 4 of the plan, and are not in this spec.
