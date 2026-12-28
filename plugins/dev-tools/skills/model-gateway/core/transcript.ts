// Keeps every answer twice: in neutral parts that any provider can get, and exactly as it came for the model that wrote it.

export type Text = { type: 'text'; text: string };
export type Image = { type: 'image'; mime: string; data: string };
export type Reasoning = { type: 'reasoning'; summary?: string };
export type Refusal = { type: 'refusal'; text?: string };
export type ToolCall = { type: 'tool_call'; id: string; name: string; args: unknown };
export type ToolResult = { type: 'tool_result'; callId: string; content: string; isError?: boolean };
export type Part = Text | Image | Reasoning | Refusal | ToolCall | ToolResult;

/** `account` is a name for the account or organisation, never its key. */
export type Origin = { adapter: string; model: string; account: string };

export type Answer = {
  role: 'assistant';
  parts: (Text | Reasoning | Refusal | ToolCall)[];
  origin: Origin;
  /** The answer as the provider wrote it. Text, because reading and writing JSON again can change its bytes. */
  raw: string;
  /** `before` of the request that led to this answer. It tells later whether anything ahead of the answer changed. */
  before: string;
};
export type Turn = { role: 'user'; parts: (Text | Image)[] } | { role: 'tool'; parts: ToolResult[] } | Answer;

/** What the target adapter knows about its provider. */
export type Target = {
  origin: Origin;
  /** The id for the n-th call that another origin made, in a form this provider accepts. */
  callId: (n: number) => string;
  resultOrder: 'as-called' | 'as-finished';
  /** `before-user-text`: when a user turn follows the results, both become one user message. */
  resultPlace: 'own-message' | 'before-user-text';
};

export type NeutralMessage = { role: 'user' | 'assistant' | 'tool'; parts: Part[] };
export type Message = NeutralMessage | { role: 'assistant'; raw: string };

export type Prepared = {
  messages: Message[];
  /** Goes into the answer to this request. */
  before: string;
  /** Answers of this same origin that go out in the neutral form, without their reasoning. */
  reasoningLeftOut: number;
};

export class Transcript {
  #turns: Turn[] = [];

  /** Turns from a saved transcript, or the ones you keep after shortening it. */
  constructor(turns: readonly Turn[] = []) {
    for (const turn of turns) this.append(turn);
  }

  get turns(): readonly Turn[] {
    return [...this.#turns];
  }

  append(turn: Turn): void {
    if (turn.role === 'tool') checkResults(turn.parts, this.#turns);
    if (turn.role === 'assistant') checkCallIds(turn);
    this.#turns.push(freeze(structuredClone(turn)));
  }

  /**
   * Builds the messages for one request. `prompt` and `tools` are what goes out with them.
   * `withoutReasoning` is for the second try after `history_changed`.
   */
  prepare(sentWith: { prompt: unknown; tools: unknown }, target: Target, { withoutReasoning = false } = {}): Prepared {
    const steps = neutralSteps(this.#turns, target);
    // Two versions grow side by side: `bare` has no reasoning at all, `kept` has all that is still valid.
    let bare: Draft = { messages: [], digest: digest(JSON.stringify([sentWith.prompt, sentWith.tools])) };
    let kept = bare;
    for (const { message, own } of steps) {
      let exact: Message = message;
      if (own) {
        // Something ahead of this answer changed, so the reasoning of all answers up to here is worthless.
        if (own.before !== kept.digest) kept = bare;
        if (own.before === kept.digest) exact = { role: 'assistant', raw: own.raw };
      }
      bare = extend(bare, message);
      kept = extend(kept, exact);
    }
    const { messages, digest: before } = withoutReasoning ? bare : kept;
    const exactAnswers = messages.filter((message) => 'raw' in message).length;
    return { messages, before, reasoningLeftOut: steps.filter((step) => step.own).length - exactAnswers };
  }
}

type Draft = { messages: Message[]; digest: string };
type Step = { message: NeutralMessage; own?: Answer };

function extend(draft: Draft, message: Message): Draft {
  // Nothing is left of an answer that was only reasoning, and an answer without calls has no results. Providers refuse an empty message.
  if ('parts' in message && message.parts.length === 0) return draft;
  return { messages: [...draft.messages, message], digest: digest(draft.digest + JSON.stringify(message)) };
}

/** All turns in the neutral form for this target. `own` marks the answers that could go out exactly as they came. */
function neutralSteps(turns: readonly Turn[], target: Target): Step[] {
  const isOwn = (turn: Turn) => turn.role === 'assistant' && sameOrigin(turn.origin, target.origin);
  const taken = new Set(turns.filter(isOwn).flatMap(callsOf).map((call) => call.id));
  let count = 0;
  const newId = () => {
    let id = target.callId(++count);
    while (taken.has(id)) id = target.callId(++count);
    return id;
  };

  const steps: Step[] = [];
  turns.forEach((turn, index) => {
    if (turn.role === 'tool') return; // comes with the calls it answers
    if (turn.role === 'user') {
      const ahead = steps.at(-1)?.message;
      const joins = target.resultPlace === 'before-user-text' && ahead?.role === 'tool';
      if (joins) steps.pop();
      steps.push({ message: { role: 'user', parts: [...(joins ? ahead.parts : []), ...turn.parts] } });
      return;
    }
    const own = isOwn(turn);
    const calls = callsOf(turn);
    const ids = new Map(calls.map((call) => [call.id, own ? call.id : newId()]));
    const parts = turn.parts
      .filter((part) => part.type !== 'reasoning')
      .map((part) => (part.type === 'tool_call' ? { ...part, id: ids.get(part.id) ?? part.id } : part));
    steps.push({ message: { role: 'assistant', parts }, own: own ? turn : undefined });
    const results = arrange(calls, resultsAfter(turns, index), target.resultOrder);
    steps.push({ message: { role: 'tool', parts: results.map((result) => ({ ...result, callId: ids.get(result.callId) ?? result.callId })) } });
  });
  return steps;
}

/** Every call gets a result, because every provider refuses a call without one. */
function arrange(calls: ToolCall[], results: ToolResult[], order: Target['resultOrder']): ToolResult[] {
  const neverRan = calls
    .filter((call) => !results.some((result) => result.callId === call.id))
    .map((call): ToolResult => ({ type: 'tool_result', callId: call.id, content: 'This call was not run.', isError: true }));
  const all = [...results, ...neverRan];
  if (order === 'as-finished') return all;
  return calls.flatMap((call) => all.filter((result) => result.callId === call.id));
}

function sameOrigin(a: Origin, b: Origin): boolean {
  return a.adapter === b.adapter && a.model === b.model && a.account === b.account;
}

function callsOf(turn: Turn | undefined): ToolCall[] {
  return turn?.role === 'assistant' ? turn.parts.filter((part) => part.type === 'tool_call') : [];
}

function resultsAfter(turns: readonly Turn[], index: number): ToolResult[] {
  const results: ToolResult[] = [];
  for (let next = turns[++index]; next?.role === 'tool'; next = turns[++index]) results.push(...next.parts);
  return results;
}

function checkResults(results: ToolResult[], turns: readonly Turn[]): void {
  const asked = turns.findLastIndex((turn) => turn.role !== 'tool');
  const answered = resultsAfter(turns, asked).map((result) => result.callId);
  const open = new Set(callsOf(turns[asked]).map((call) => call.id).filter((id) => !answered.includes(id)));
  for (const { callId } of results) {
    if (!open.delete(callId)) throw new Error(`result for ${callId}: the answer right before it has no open call with this id`);
  }
}

function checkCallIds(answer: Answer): void {
  const ids = callsOf(answer).map((call) => call.id);
  if (new Set(ids).size < ids.length) throw new Error('two calls in one answer have the same id, so their results cannot be told apart');
}

function freeze<T>(value: T): T {
  if (typeof value === 'object' && value !== null) Object.values(Object.freeze(value)).forEach(freeze);
  return value;
}

/** FNV-1a. It notices a change; it does not protect against somebody who wants to hide one. */
function digest(text: string): string {
  let hash = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) hash = Math.imul(hash ^ text.charCodeAt(i), 0x01000193);
  return (hash >>> 0).toString(16);
}
