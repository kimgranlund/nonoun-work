// The only place that tries again. Switch off the retries of every layer below: two layers with three tries make nine calls.

import { GatewayError, nextStep } from './errors.ts';
import type { ErrorKind } from './errors.ts';

export type Limits = {
  /** All tries together, over all models. */
  tries: number;
  /** For the whole call, waits included. */
  deadlineMs: number;
  /** A longer wait than this counts as "go to the next model". */
  maxWaitMs?: number;
  firstWaitMs?: number;
  allowOther?: readonly ErrorKind[];
};

export type Attempt<Model> = {
  model: Model;
  /** Hand it to `fetch`. It fires at the deadline. */
  signal: AbortSignal;
  /** Why the try before failed: the next request may need more room, or no old reasoning. */
  last: GatewayError | undefined;
  /** Call it right before the first output is shown and right before a tool runs. After that nothing starts again. */
  commit: () => void;
};

export type Timing = { now: () => number; sleep: (ms: number) => Promise<void>; random: () => number };

const realTiming: Timing = {
  now: () => Date.now(),
  sleep: (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
  random: () => Math.random(),
};

/** Runs one model turn. `models` is the order to try them in. */
export async function withRetry<Model, Result>(
  models: readonly Model[],
  run: (attempt: Attempt<Model>) => Promise<Result>,
  limits: Limits,
  timing: Timing = realTiming,
): Promise<Result> {
  const end = timing.now() + limits.deadlineMs;
  const stop = new AbortController();
  let timer: ReturnType<typeof setTimeout> | undefined;
  const deadline = new Promise<never>((_, reject) => {
    timer = setTimeout(() => {
      stop.abort(new GatewayError('own_limit', `no answer within ${limits.deadlineMs} ms`));
      reject(stop.signal.reason);
    }, limits.deadlineMs);
  });

  const queue = [...models];
  let failures: ErrorKind[] = [];
  let last: GatewayError | undefined;
  let committed = false;
  const commit = () => { committed = true; };

  try {
    for (let tries = 1; ; tries++) {
      try {
        return await Promise.race([run({ model: queue[0], signal: stop.signal, last, commit }), deadline]);
      } catch (error) {
        if (stop.signal.aborted) throw stop.signal.reason;
        if (!(error instanceof GatewayError) || committed || tries >= limits.tries) throw error;
        last = error;
      }
      const { kind, retryAfterMs } = last;
      const wait = retryAfterMs ?? growingWait(failures.length, limits.firstWaitMs ?? 500, timing.random());
      const waitFits = wait <= (limits.maxWaitMs ?? Infinity) && timing.now() + wait < end;
      const step = nextStep(kind, failures.filter((seen) => seen === kind).length, { waitFits, allowOther: limits.allowOther });
      if (step === 'same') {
        failures.push(kind);
        await timing.sleep(wait);
      } else {
        queue.shift();
        failures = [];
        if (step === 'stop' || queue.length === 0) throw last;
      }
    }
  } finally {
    clearTimeout(timer);
  }
}

/** Doubles each time. The chance in it keeps many clients from coming back at the same moment. */
function growingWait(failures: number, firstWaitMs: number, random: number): number {
  return firstWaitMs * 2 ** failures * (0.5 + random / 2);
}
