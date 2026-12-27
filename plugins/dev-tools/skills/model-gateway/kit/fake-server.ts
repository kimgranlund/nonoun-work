// Stands in for a provider, on this machine only. It answers from a script and remembers every request.

import { readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import type { AddressInfo } from 'node:net';
import { setTimeout as sleep } from 'node:timers/promises';

export type Seen = { method: string; path: string; headers: Record<string, string>; body: string };

export type FakeAnswer = {
  status?: number;
  headers?: Record<string, string>;
  body?: string;
  /** How long it waits before it says anything. */
  waitMs?: number;
  /** After the body: a proper end, silence on an open connection, or a lost connection. */
  then?: 'end' | 'silence' | 'break';
};

/** A list is given out in order, and its last answer repeats. */
export type Script = FakeAnswer[] | ((request: Seen, count: number) => FakeAnswer);

export type FakeServer = { address: string; seen: Seen[]; close: () => Promise<void> };

export async function startFakeServer(script: Script): Promise<FakeServer> {
  const seen: Seen[] = [];
  const server = createServer(async (request, response) => {
    let body = '';
    for await (const piece of request.setEncoding('utf8')) body += piece;
    seen.push({ method: request.method!, path: request.url!, headers: request.headers as Record<string, string>, body });
    const answer = Array.isArray(script) ? script[Math.min(seen.length, script.length) - 1] : script(seen.at(-1)!, seen.length);
    if (answer.waitMs) await sleep(answer.waitMs, undefined, { ref: false });
    response.writeHead(answer.status ?? 200, { 'content-type': 'text/event-stream', ...answer.headers });
    response.flushHeaders();
    if (answer.then === 'silence') response.write(answer.body ?? '');
    else if (answer.then === 'break') response.write(answer.body ?? '', () => response.destroy());
    else response.end(answer.body);
  });
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { address, port } = server.address() as AddressInfo;
  return {
    address: `http://${address}:${port}`,
    seen,
    close: () => new Promise((resolve) => {
      server.close(() => resolve());
      server.closeAllConnections(); // also the silent ones
    }),
  };
}

export type Recording =
  | 'text' | 'one-call' | 'two-calls' | 'reasoning-and-call' | 'refusal'
  | 'cut-off' | 'cut-call' | 'error-inside' | 'unknown-event';

/** An answer from `recorded/`. The files are written from the documentation of the providers, not recorded live. */
export function recorded(format: string, name: Recording): FakeAnswer & { body: string } {
  return { body: readFileSync(new URL(`./recorded/${format}/${name}.sse`, import.meta.url), 'utf8') };
}

/** An error that comes with its own status, before any stream. */
export function errorBefore(format: string): FakeAnswer & { status: number; body: string } {
  const { status, headers, body } = JSON.parse(readFileSync(new URL(`./recorded/${format}/error-before.json`, import.meta.url), 'utf8'));
  return { status, headers: { ...headers, 'content-type': 'application/json' }, body: JSON.stringify(body) };
}

export const signatureOf = (format: string) => `made-up-signature-${format}`;
