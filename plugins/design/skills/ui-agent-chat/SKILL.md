---
name: ui-agent-chat
description: Build or review the chat in an app whose agent changes the same document as the person. Covers sending and Stop, progress and the model that answered, safe rendering, announcements and scroll, what the app says changed, edits by both, how an answer ends, work without the model, reload and retry. NOT for typed commands (app-as-cli), providers and streaming (model-gateway), live regions or focus in general (ui-interaction-dev) or wording (ui-content).
---

# Agent chat

Rules for the conversation in an app where a person and an agent change one document.

## How to use

For a build, apply every rule. For a review, try each check and report each rule as pass, fail or not tried. Say whether it was seen running or only read in the code. Give no total score: one good part does not make up for a missing one.

Each rule has a reason, a check, a control (a fault the check must catch) and a source. "Design rule, test to follow" means that no public source is claimed and no test exists yet.

"Seen in several (n of 5)" counts how many of five apps, read in December 2026, had the gap.

## Neighbours

| Question | Skill |
|---|---|
| Typed commands and what they do | `dev-tools:app-as-cli` |
| Providers, fallback and streaming | `dev-tools:model-gateway` |
| Live regions, focus and keyboard in general | `ui-interaction-dev` |
| The words of a message or label | `ui-content` |

## 1. Sending and stopping

### send.composition
Enter does not send while a word is being composed.
- Reason: an input method uses Enter to confirm the word.
- Check: Enter with `isComposing` true, then Enter with `keyCode` 229, then a plain Enter. Only the last one sends, once.
- Control: send on every Enter.
- Source: [Chrome: IME-safe enter to submit](https://developer.chrome.com/docs/modern-web-guidance/guides/forms/ime-safe-enter-submit). Seen in several (2 of 5).

### send.keep-failed
A failed message comes back, with the reason.
- Reason: the person should not type it again.
- Check: fail once with a network error and once with status 500. The text is in the box or one action away, and any newer draft is kept.
- Control: clear the box on send and drop the text on failure.
- Source: design rule, test to follow. Seen in several (5 of 5).

### send.stop
Stop ends the request, through to the provider.
- Reason: hiding the answer does not end the work or its cost.
- Check: stop a slow answer. The server sees the request end, no later step runs, the text so far stays and the box is ready.
- Control: stop drawing but leave the request open.
- Source: [MDN: AbortController](https://developer.mozilla.org/en-US/docs/Web/API/AbortController) for the browser side; the provider side is a design rule, test to follow. Seen in several (2 of 5).

## 2. While it works

### work.steps
Show work at once, as steps in plain words, folded when done.
- Reason: silence looks like failure.
- Check: delay the answer. Within 5 seconds there is a visible sign and a spoken one. When done, the steps fold and can be opened.
- Control: show nothing until the first word.
- Source: [WCAG 4.1.3 Status Messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html) for the spoken sign; the rest is a design rule, test to follow.

### work.model
Name the model that answered.
- Reason: after a fallback, the model asked for is not the one that answered.
- Check: answer with another model name than the request's. The page shows and reads out the one that answered.
- Control: print the requested model.
- Source: design rule, test to follow. Seen in several (3 of 5).

## 3. The answer

### answer.safe
Draw a small fixed set of elements, never raw HTML.
- Reason: model output is untrusted input.
- Check: answer with HTML, a script link, a list and code. Nothing runs; the list and code are drawn.
- Control: assign the answer to `innerHTML`.
- Source: [OWASP LLM05: Improper Output Handling](https://genai.owasp.org/llmrisk/llm052025-improper-output-handling/).

### answer.announce
Announce each finished answer once. The log itself is silent.
- Reason: reading every piece is noise, and reading nothing hides the answer.
- Check: record live regions during a streamed answer: no pieces, one announcement at the end. The `log` role is polite by default, so set `aria-live="off"` on it and use a separate status region. Then listen with a screen reader.
- Control: leave the streaming log live.
- Source: [WAI-ARIA 1.2: log](https://www.w3.org/TR/wai-aria-1.2/#log). Seen in several (4 of 5).

### answer.scroll
A reader who scrolled up keeps the place.
- Reason: new text must not move what is being read.
- Check: scroll up during an answer. No jump, and a control leads back to the end.
- Control: scroll to the end on every piece.
- Source: design rule, test to follow.

## 4. What happened

### outcome.grounded
The app states what changed, from what ran, not from what the model says.
- Reason: a model can claim a change that never ran.
- Check: the answer claims a change with no action behind it: the app does not confirm it. Run an action whose result cannot be read back: the app says "Applied, could not verify".
- Control: build the confirmation from the answer text.
- Source: design rule, test to follow.

## 5. Two hands on one document

### edit.awareness
The agent learns what the person changed, and never overwrites it without asking.
- Reason: the agent's copy can be stale.
- Check: edit by hand, then have the agent change the same part. It is told, or stops and asks.
- Control: write from the copy taken before the edit.
- Source: design rule, test to follow.

### edit.undo
Undo removes the agent's change and keeps later hand edits.
- Reason: undoing the agent must not cost the person their work.
- Check: agent change, hand edit elsewhere, undo the agent's change.
- Control: restore a whole-document snapshot.
- Source: design rule, test to follow.

## 6. Endings

### end.distinct
Done, stopped, cut off, refused and limit reached each look different and offer a next step.
- Reason: a cut answer can pass for a finished one.
- Check: play each ending. Each has its own words and a next step, such as Continue. Include an answer cut at the token limit.
- Control: show every ending as done.
- Source: [Claude API: stop reasons](https://docs.claude.com/en/api/handling-stop-reasons) shows that providers report different endings; the display is a design rule, test to follow.

## 7. Without the model

### offline.usable
Typed commands, undo and reading keep working.
- Reason: the document belongs to the person, not the model.
- Check: block the model server. The page says so; commands, undo and reading work.
- Control: disable the whole page on a model error.
- Source: design rule, test to follow.

## 8. Later

### later.reload
A chat survives a reload, or the page says beforehand that it will not.
- Reason: a lost talk takes its context with it.
- Check: reload after an answer.
- Control: keep the chat only in memory and say nothing.
- Source: design rule, test to follow.

### later.retry
A message can be edited or retried without typing it again.
- Reason: a poor or failed answer often needs only a small change.
- Check: look for edit or retry after an answer and after a failure. A retry does not repeat an action that already ran.
- Control: offer neither.
- Source: design rule, test to follow. Seen in several (none of the five had edit or retry).
