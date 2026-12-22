# Write instructions

Help, steps, agent replies and recovery messages. The advice adapts ideas from ASD Simplified Technical English; the
examples, thresholds and rubric are editorial choices, and use an invented music tool. The product's own terms and
verified behaviour come first.

Contents: [Rules](#rules) · [Plain words](#plain-words) · [Worked example](#worked-example-compare-a-bass-sound-before-and-after-a-filter-edit) · [Full review](#full-review)

## Rules

**Use the same term for the same thing. Tell the reader what to do, what to expect and how to recover.** Keep the musical reason for an action in the introduction. Give each step a clear action and a way to check the result.

The [ASD-STE100 FAQ](https://www.asd-ste100.org/STE_faq.html) describes a controlled dictionary, writing rules and permitted specialist terms. We adapt that approach for product help, tutorials, agent guidance and recovery messages. Our examples use local vocabulary. Formal STE compliance would require checking the full standard and dictionary.

1. **Control the vocabulary.** Record each preferred term, meaning, grammatical role, allowed context and common aliases. Use the product’s exact label in a step. Keep necessary specialist words. Explain an unfamiliar term when the reader first needs it.
2. **Put prerequisites first.** If the reader needs a file, permission or particular state, say so before the action. Put irreversible consequences before the decision. Keep required steps out of notes.
3. **Give a direct instruction.** Start the action with a verb. Separate successive actions into numbered steps. Keep actions together only when they must happen at the same time, as in “Hold Shift while you drag the value field.”
4. **Make responsibility explicit.** Use commands for the reader’s actions. Use sentences with a named actor for system behaviour. Distinguish what the agent suggests, what it attempted and what actually changed.
5. **Include a check.** Show the exact value, file, sound or state the reader should get. Keep subjective judgements with the listener. Explain how to correct a mistake, and promise undo only where it works.

[ASD-STE100 Issue 9, section 5](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=87) sets a 20-word limit for procedural sentences. Our editorial default flags longer sentences for review. Preserve exact control names, commands, units and conditions. This threshold does not apply to headlines, dialogue or storytelling.

## Plain words

**Plain words.** Prefer the short, common word, unless the longer one is the product's own term.

| Instead of | Write |
|---|---|
| initiate | start |
| commence | start |
| terminate | stop |
| utilize | use |
| prior to | before |
| subsequent to | after |
| in order to | to |
| in the event that | if |
| ascertain | find out |

`node scripts/words.mjs instruction "Start the export before you close the file."` finds "Please", these words and a
sentence over 20 words. It cannot tell whether a step is true or in the right order.

## Worked example: compare a bass sound before and after a filter edit

**Purpose.** Listen for the attack of each bass note. Decide how much of that edge to keep.

**Starting state.** The bass is playing through a low-pass filter. The cutoff reads 2000 Hz. This example assumes the filter edit supports undo.

1. Set the bass filter’s cutoff to 800 Hz.
2. Listen to the start of each bass note.
3. Choose **Undo** to hear the original sound.

**Check.** The cutoff should read 2000 Hz again. If it still reads 800 Hz, set the cutoff to 2000 Hz manually.

**Proposed agent wording.** A suggestion could read “Try lowering the cutoff to 800 Hz.” After a confirmed edit, the agent can say “I lowered the cutoff from 2000 Hz to 800 Hz.” If the edit failed, report the reason and the last verified value. If the current value is unknown, ask the reader to check the readout.

## Full review

Use the local rubric below for task copy. Score only applicable rows. Record which control, state, build and input method you checked. A review of a draft can assess the wording. Leave product verification open until someone performs the task.

| Check | 0 · rewrite | 1 · revise or verify | 2 · pass |
|---|---|---|---|
| Purpose | The heading or label misleads | A reader has to try the action to understand it | A reader predicts the destination, input or outcome in context |
| Vocabulary | One term names two things | The same action has unexplained aliases | The UI, help and agent agree on names and meanings |
| Procedure | A required condition comes too late | A step combines successive actions or hides who acts | A reader follows the steps in order without guessing |
| Result and recovery | The copy reports an unverified change or promises unavailable undo | The result is unclear or the recovery is untested | A reviewer confirms the result and the recovery path or irreversible consequence |
| Accessible delivery | A control is unnamed, misleading or indistinguishable | Only the visual layout has been reviewed | A reviewer checks the heading list, visible labels, accessible names, roles and changing states in the target interface |

**Recommended release check.** Require a pass on every applicable task row when the project adopts this rubric. Mark untested behaviour as pending. Record any separate accessibility defects. A short control label earns its place through recognition. It does not need a metaphor, a complete sentence or a sales claim.

Record
surface, state, before, after, evidence, score or pending, owner and next check. Test with assistive technology on the real
control, or mark that row pending; for how, use `ui-interaction-dev` if it is installed. Never infer a successful task from a screenshot.
