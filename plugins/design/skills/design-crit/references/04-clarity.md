# Stage 4 — Braun-inspired control grammar and controlled-language review

## Own

Honest operation: consistent distinctions among actions, selections, navigation, status and unavailable controls. Language should make the established model understandable, not compensate for a broken model. This lens translates functional product-design principles to software; it is not a demand for decorative austerity.

## Ask after domain, sequence and structure are settled

- Does each control reveal what it will do and what object/scope it affects?
- Are the same tasks, entities, states and results named consistently?
- Do different operations accidentally share one generic label, such as Retry, Done or Clear?
- Is the language familiar to these users, concise without becoming cryptic, and free of unnecessary implementation jargon?
- Do feedback and errors distinguish pending, complete, partial, failed and uncertain outcomes when relevant?
- Does an error offer an available remedy, rather than blame or an action that cannot address its cause?
- Can hierarchy distinguish the primary commitment, ordinary actions/menus, selected navigation, status and disability without relying on color alone?

## Check the reader’s prediction

Read the heading outline, then predict each action from the control and its group before trying it.
Compare the label, instruction, agent reply and recovery against one success and one failure where
available. They pass when all of these hold:

- **Label.** A reader predicts the result and what it affects before trying it. An action starts with a verb and names
  its object if two are offered. A field names its quantity, with the unit beside the value, and stays visible after entry.
  A toggle keeps one name and shows its state separately. A repeated icon names its item. The accessible name contains the visible text.
- **Terms.** One term names one thing in the UI, the help and the agent's replies.
- **Instruction.** A prerequisite or an irreversible consequence comes before the step, each step is one action that starts
  with a verb, and the reader is told what they should then see. Flag a sentence over 20 words for review.
- **Confirmation.** It names the object and the consequence before the reader commits, and the safe way out is clear.
- **Reply.** It says who acts, keeps a suggestion, an attempt and a completed change apart, and reports only a verified
  change, or the reason it failed and the last verified value.
- **Recovery.** It gives the problem, the state that remains and the next valid action, and promises undo only where undo works.

For a scored rubric, use `ui-content` (task language) if it is installed. Cite the exact mismatch
and a retest in the normal finding. Mark unobserved states pending. Keep existing review severity.

## Evaluate

| Criterion | Supported when |
| --- | --- |
| Vocabulary consistency | One preferred term per concept; differences in wording reflect real semantic differences. |
| Action honesty | Labels name the operation and enough scope to predict the consequence; controls do not imply unsupported behavior. |
| State/result clarity | Feedback describes what happened and what remains; uncertainty is not mislabeled failure or success. |
| Recovery usefulness | Cause, retained work and viable next action are clear; recovery does not introduce an unacknowledged side effect. |
| Control grammar | Equivalent controls share treatment; destructive, selected, disabled and primary states are distinguishable. |

Produce a small controlled-language table for changed concepts: concept → preferred term → avoid/alias → context. Distinguish task names, action verbs, in-progress states, completed results and recovery actions. Follow domain vocabulary from stage 1 and existing product/localization guidance; do not invent a universal dictionary or claim uncited copy rules are standards.

Examples are semantic, not mandatory strings: regenerating an answer is not resuming it; checking uncertain delivery is not resending; selecting files is not necessarily uploading or attaching them. If the intended operation is unknown, route it upstream rather than guessing a better-sounding label.

Live reading (optional worked example, when a person reads a value that updates without an action, such as a meter or progress indicator):
- Predict: name the viewer's decision, the mark they would follow and which end is zero. For the input 20 → 80 → 30, expect current values 20, 80, 30 and a peak of 20, 80, 80: the peak holds on the drop.
- Replay: play the sequence at normal size and speed. Record observed against expected values, and mark each property observed or inferred. Tell zero, current and peak apart.
- Reversed values: observed current values of 80, 20, 70, or a peak that tracks the current value, are a wrong mapping. Route them to the mapping owner, not to the visual treatment.
- Misleading emphasis: values are correct, but the dominant dark region is the remainder and shrinks as the number rises. Hierarchy needs a correction: quiet the remainder, make the signal the stronger mark, keep zero and the held peak distinct.
- Evidence: one still leaves timing and live binding unknown.

Keep user copy separate from authoring annotations. Accessible names should agree with visible labels and add needed context; never hide a confusing visible action behind an explanatory accessible name. Precise technical measurements may belong in interaction feedback or accessibility values rather than permanent everyday chrome.

## Exit

Return specific before/after copy and control-treatment changes with reasons. Reopen upstream design only with evidence. Do not claim the interface is accessible or usable solely because its words and visual hierarchy are consistent.

Seed inside-out validation with concrete action → state/result → recovery traces; where nothing is pressed, a signal change (a value that updates on its own) may start the trace instead. Name what actually changes, what remains provisional and what happens next. If the trace does not support the visible promise, identify the responsible upstream layer before proposing a label change.
