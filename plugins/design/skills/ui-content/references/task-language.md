# Label controls and write instructions

The W3C references explain accessibility requirements. The procedural advice adapts ASD Simplified Technical English.
The examples, case, review thresholds and workflow are editorial choices. Follow the product’s casing,
terminology and verified behaviour. The examples use an illustrative music tool.

## How to name controls and sections people can find

**A heading tells people where they are going. A label tells them what they can do or enter.** Before someone acts, they should be able to predict the result and identify what the action affects. Give the reader enough information to choose between similar actions.

[W3C’s guidance on headings and labels](https://www.w3.org/WAI/WCAG22/Understanding/headings-and-labels.html) explains WCAG 2.2 success criterion 2.4.6, Level AA. When a heading or label is present, it needs to describe the subject or purpose accurately. A single word can work in context. The editorial test for a headline that travels alone is deliberately stricter.

### Choose the words for the decision

| Surface | Writing principle | Music software example |
|---|---|---|
| Heading | Name the subject and the distinction that matters here. Read the page as a list of headings. | Replace “Keep the patch in reach” with “How to edit the patch behind a mix”. |
| Setting or field | Name the quantity or expected input. Keep the label visible after entry. Show the unit beside the value. | Label the field “cutoff”. Show “800 Hz”. In a bank of filters, identify the filter too. |
| Action | Start with a verb. Name the object when more than one action or output is possible. | “save patch” preserves an editable patch. “export audio” produces a recording. “save” alone hides the difference when both are offered. |
| Toggle | Keep the setting name stable. Expose its state separately. | “bypass” names the setting. A switch indicates whether bypass is on or off. |
| Repeated icon | Name its purpose and identify the affected item. Explain an unfamiliar symbol in visible text. | Give the three-dot button in the short echo row the accessible name “actions for short echo”. |
| Confirmation | State the object and the consequence before the reader commits. Make the safe exit clear. | “Replace the saved sound ‘bass’? You can’t undo this.” Offer “replace sound” and “cancel”. |
| Recovery | Explain the problem, the state that remains and the next valid action. | “0 Hz is outside the filter range. Cutoff stayed at 2000 Hz. Enter a value from 20 to 20000 Hz.” |

**Check words and implementation separately.** Inspect the visible heading outline and the controls in their groups. Then check the programmatic structure, the accessible names, roles and states, and any instructions a field needs. A helpful hidden name cannot rescue a misleading visible label. Where a control has visible text, keep that text in its accessible name. Our default is to put it first.

Use the corresponding W3C checks for [structure and relationships](https://www.w3.org/WAI/WCAG22/Understanding/info-and-relationships.html), [input labels and instructions](https://www.w3.org/WAI/WCAG22/Understanding/labels-or-instructions.html), [name, role and value](https://www.w3.org/WAI/WCAG22/Understanding/name-role-value.html) and [visible text in the accessible name](https://www.w3.org/WAI/WCAG22/Understanding/label-in-name.html). These address separate accessibility requirements. An editorial pass alone cannot establish WCAG conformance.

## How to write instructions people can follow and verify

**Use the same term for the same thing. Tell the reader what to do, what to expect and how to recover.** Keep the musical reason for an action in the introduction. Give each step a clear action and a way to check the result.

The [ASD-STE100 FAQ](https://www.asd-ste100.org/STE_faq.html) describes a controlled dictionary, writing rules and permitted specialist terms. We adapt that approach for product help, tutorials, agent guidance and recovery messages. Our examples use local vocabulary. Formal STE compliance would require checking the full standard and dictionary.

1. **Control the vocabulary.** Record each preferred term, meaning, grammatical role, allowed context and common aliases. Use the product’s exact label in a step. Keep necessary specialist words. Explain an unfamiliar term when the reader first needs it.
2. **Put prerequisites first.** If the reader needs a file, permission or particular state, say so before the action. Put irreversible consequences before the decision. Keep required steps out of notes.
3. **Give a direct instruction.** Start the action with a verb. Separate successive actions into numbered steps. Keep actions together only when they must happen at the same time, as in “Hold Shift while you drag the value field.”
4. **Make responsibility explicit.** Use commands for the reader’s actions. Use sentences with a named actor for system behaviour. Distinguish what the agent suggests, what it attempted and what actually changed.
5. **Include a check.** Show the exact value, file, sound or state the reader should get. Keep subjective judgements with the listener. Explain how to correct a mistake, and promise undo only where it works.

[ASD-STE100 Issue 9, section 5](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=87) sets a 20-word limit for procedural sentences. Our editorial default flags longer sentences for review. Preserve exact control names, commands, units and conditions. This threshold does not apply to headlines, dialogue or storytelling.

### Worked example — compare a bass sound before and after a filter edit

**Purpose.** Listen for the attack of each bass note. Decide how much of that edge to keep.

**Starting state.** The bass is playing through a low-pass filter. The cutoff reads 2000 Hz. This example assumes the filter edit supports undo.

1. Set the bass filter’s cutoff to 800 Hz.
2. Listen to the start of each bass note.
3. Choose **undo** to hear the original sound.

**Check.** The cutoff should read 2000 Hz again. If it still reads 800 Hz, set the cutoff to 2000 Hz manually.

**Proposed agent wording.** A suggestion could read “Try lowering the cutoff to 800 Hz.” After a confirmed edit, the agent can say “I lowered the cutoff from 2000 Hz to 800 Hz.” If the edit failed, report the reason and the last verified value. If the current value is unknown, ask the reader to check the readout.

### How to review a control and its instructions together

Use the local rubric below for task copy. Score only applicable rows. Record which control, state, build and input method you checked. A review of a draft can assess the wording. Leave product verification open until someone performs the task.

| Check | 0 · rewrite | 1 · revise or verify | 2 · pass |
|---|---|---|---|
| Purpose | The heading or label misleads | A reader has to try the action to understand it | A reader predicts the destination, input or outcome in context |
| Vocabulary | One term names two things | The same action has unexplained aliases | The UI, help and agent agree on names and meanings |
| Procedure | A required condition comes too late | A step combines successive actions or hides who acts | A reader follows the steps in order without guessing |
| Result and recovery | The copy reports an unverified change or promises unavailable undo | The result is unclear or the recovery is untested | A reviewer confirms the result and the recovery path or irreversible consequence |
| Accessible delivery | A control is unnamed, misleading or indistinguishable | Only the visual layout has been reviewed | A reviewer checks the heading list, visible labels, accessible names, roles and changing states in the target interface |

**Recommended release check.** Require a pass on every applicable task row when the project adopts this rubric. Mark untested behaviour as pending. Record any separate accessibility defects. A short control label earns its place through recognition. It does not need a metaphor, a complete sentence or a sales claim.

For a quick edit, return the revised copy and any unresolved behaviour. For a structured review, record
surface, state, before, after, evidence, score or pending, owner and next check. Refer implementation and
assistive technology testing to ui-interaction-dev. Never infer a successful task from a screenshot.
