// One list of error kinds. An adapter turns every failure into one of them, and nothing else decides what comes next.

export type ErrorKind =
  | 'rate_limit' // too many calls, often with a wait time
  | 'overloaded' // the provider has no room now
  | 'network' // connection lost
  | 'timeout' // no answer in time
  | 'interrupted' // the stream ended without its final event
  | 'quota' // the budget at the provider is used up
  | 'auth' // key missing or wrong
  | 'permission' // key is fine, but may not do this
  | 'bad_request' // the provider refused what we built
  | 'unsupported_setting' // the model lacks a setting that was asked for
  | 'too_long' // more than the model can read
  | 'refusal' // the model declined
  | 'bad_output' // the answer was cut off or breaks the schema
  | 'cut_tool_call' // the answer ended inside a tool call
  | 'bad_tool_input' // the input of a tool call is not JSON
  | 'history_changed' // the provider refused old reasoning, because something before it changed
  | 'own_limit'; // we stopped it ourselves: deadline, budget, number of steps

export class GatewayError extends Error {
  readonly kind: ErrorKind;
  /** How long the provider asked us to wait. */
  readonly retryAfterMs: number | undefined;

  constructor(kind: ErrorKind, message: string, retryAfterMs?: number) {
    super(message);
    this.name = 'GatewayError';
    this.kind = kind;
    this.retryAfterMs = retryAfterMs;
  }
}

/** The words of whatever was thrown: an error, a text, nothing, or an object that has no words. It never throws itself. */
export function wordsOf(error: any): string {
  try {
    return String(error?.message ?? error);
  } catch { // an object without a prototype, for example, has no way to become a text
    return 'it threw something that cannot be written as text';
  }
}

export type NextStep = 'same' | 'other' | 'stop';

/** `again`: how often the same model may try once more. `then`: what follows. */
const ADVICE: Record<ErrorKind, { again: number; then: 'other' | 'stop' }> = {
  rate_limit: { again: 2, then: 'other' },
  overloaded: { again: 2, then: 'other' },
  network: { again: 2, then: 'other' },
  timeout: { again: 2, then: 'other' },
  interrupted: { again: 2, then: 'other' },
  quota: { again: 0, then: 'stop' },
  auth: { again: 0, then: 'stop' },
  permission: { again: 0, then: 'stop' },
  bad_request: { again: 0, then: 'stop' },
  unsupported_setting: { again: 0, then: 'stop' },
  too_long: { again: 0, then: 'other' },
  refusal: { again: 0, then: 'stop' },
  bad_output: { again: 1, then: 'other' }, // with more room for the output
  cut_tool_call: { again: 1, then: 'other' }, // with more room for the output
  bad_tool_input: { again: 1, then: 'other' },
  history_changed: { again: 1, then: 'stop' }, // without the old reasoning
  own_limit: { again: 0, then: 'stop' },
};

export type StepRules = {
  /** Is the wait before the next try short enough? */
  waitFits?: boolean;
  /** Kinds that normally stop, but for which the project has decided that another model may answer: `quota`, `refusal`. */
  allowOther?: readonly ErrorKind[];
};

/** `before`: how often this model already failed with this kind. */
export function nextStep(kind: ErrorKind, before = 0, { waitFits = true, allowOther = [] }: StepRules = {}): NextStep {
  const { again, then } = ADVICE[kind];
  if (before < again && waitFits) return 'same';
  return allowOther.includes(kind) ? 'other' : then;
}
