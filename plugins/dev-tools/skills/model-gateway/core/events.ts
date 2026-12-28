// Reads server-sent events: https://html.spec.whatwg.org/multipage/server-sent-events.html
// `id` and `retry` serve reconnecting, which a gateway never does, so they are skipped like any unknown field.

export type ServerEvent = { event: string; data: string };

export class EventParser {
  #decoder = new TextDecoder();
  #line = '';
  #afterCr = false;
  #event = '';
  #data: string[] = [];

  /** Takes the next bytes and returns the events they complete. What is still open at the end of the stream is dropped. */
  push(bytes: Uint8Array): ServerEvent[] {
    let text = this.#decoder.decode(bytes, { stream: true });
    if (text === '') return [];
    // A CR ends its line at once, because the LF that may follow can be a long wait away.
    if (this.#afterCr && text.startsWith('\n')) text = text.slice(1);
    this.#afterCr = text.endsWith('\r');
    const lines = (this.#line + text).split(/\r\n|\n|\r/);
    this.#line = lines.pop() ?? '';
    return lines.flatMap((line) => this.#read(line));
  }

  #read(line: string): ServerEvent[] {
    if (line === '') return this.#finish();
    const [, field, value] = /^([^:]*):? ?(.*)$/s.exec(line) ?? [];
    if (field === 'event') this.#event = value;
    if (field === 'data') this.#data.push(value);
    return [];
  }

  #finish(): ServerEvent[] {
    const done = this.#data.length > 0 ? [{ event: this.#event || 'message', data: this.#data.join('\n') }] : [];
    this.#event = '';
    this.#data = [];
    return done;
  }
}

/** Reads the body of a response. Leaving the loop early stops the network call. */
export async function* readEvents(body: ReadableStream<Uint8Array>): AsyncGenerator<ServerEvent> {
  const parser = new EventParser();
  const reader = body.getReader();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return;
      yield* parser.push(value);
    }
  } finally {
    await reader.cancel();
  }
}
