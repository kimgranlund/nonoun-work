import assert from 'node:assert/strict';
import { test } from 'node:test';
import { EventParser, readEvents } from '../core/events.ts';
import type { ServerEvent } from '../core/events.ts';

// Made up for this parser, from no provider. Each has the result the standard asks for, written by hand.
const samples: { name: string; stream: string; events: ServerEvent[] }[] = [
  {
    name: 'lines that end with LF',
    stream: 'event: step\ndata: one\n\ndata: two\n\n',
    events: [{ event: 'step', data: 'one' }, { event: 'message', data: 'two' }],
  },
  {
    name: 'lines that end with CR LF',
    stream: 'event: step\r\ndata: one\r\n\r\ndata: two\r\n\r\n',
    events: [{ event: 'step', data: 'one' }, { event: 'message', data: 'two' }],
  },
  {
    name: 'lines that end with CR',
    stream: 'event: step\rdata: one\r\rdata: two\r\r',
    events: [{ event: 'step', data: 'one' }, { event: 'message', data: 'two' }],
  },
  {
    name: 'several data lines form one event',
    stream: 'data: one\ndata:\ndata: three\n\n',
    events: [{ event: 'message', data: 'one\n\nthree' }],
  },
  {
    name: 'only one space after the colon goes away, and later colons stay',
    stream: 'data:none\ndata:  two\ndata: a: b\n\n',
    events: [{ event: 'message', data: 'none\n two\na: b' }],
  },
  {
    name: 'comments and unknown fields are skipped, a field without a colon is empty',
    stream: ': still here\n:data: hidden\n\nid: 7\nretry: 10\ndata\ndatum: no\n\n',
    events: [{ event: 'message', data: '' }],
  },
  {
    name: 'an event without data is none, and its name does not leak into the next',
    stream: 'event: empty\n\ndata: one\n\n',
    events: [{ event: 'message', data: 'one' }],
  },
  {
    name: 'an event that is not finished is dropped',
    stream: 'data: one\n\nevent: late\ndata: lost\n',
    events: [{ event: 'message', data: 'one' }],
  },
  {
    name: 'characters of two, three and four bytes',
    stream: 'data: \u00fc \u20ac \u{1f600}\r\n\r\n',
    events: [{ event: 'message', data: '\u00fc \u20ac \u{1f600}' }],
  },
  {
    name: 'the line and paragraph separators of Unicode end no line',
    stream: 'data: a\u2028b\u2029c\n\n',
    events: [{ event: 'message', data: 'a\u2028b\u2029c' }],
  },
  {
    name: 'a byte order mark at the start',
    stream: '\ufeffdata: one\n\n',
    events: [{ event: 'message', data: 'one' }],
  },
];

function parse(...pieces: Uint8Array[]): ServerEvent[] {
  const parser = new EventParser();
  return pieces.flatMap((piece) => parser.push(piece));
}

for (const { name, stream, events } of samples) {
  test(`${name}: the same result for a cut at every byte`, () => {
    const bytes = new TextEncoder().encode(stream);
    for (let cut = 0; cut <= bytes.length; cut++) {
      assert.deepEqual(parse(bytes.subarray(0, cut), bytes.subarray(cut)), events, `cut at byte ${cut}`);
    }
    assert.deepEqual(parse(...Array.from(bytes, (byte) => Uint8Array.of(byte))), events, 'one byte at a time');
  });
}

test('an empty piece between CR and LF changes nothing', () => {
  const encode = (text: string) => new TextEncoder().encode(text);
  assert.deepEqual(parse(encode('data: one\r'), encode(''), encode('\ndata: two\r\n\r\n')), [{ event: 'message', data: 'one\ntwo' }]);
});

test('an event that ends with CR comes out without waiting for more', () => {
  assert.deepEqual(parse(new TextEncoder().encode('data: one\r\r')), [{ event: 'message', data: 'one' }]);
});

function streamOf(...pieces: string[]) {
  const seen = { cancelled: false };
  const body = new ReadableStream<Uint8Array>({
    pull(controller) {
      const piece = pieces.shift();
      if (piece === undefined) controller.close();
      else controller.enqueue(new TextEncoder().encode(piece));
    },
    cancel() { seen.cancelled = true; },
  });
  return { body, seen };
}

test('readEvents reads a whole body', async () => {
  const events: ServerEvent[] = [];
  for await (const event of readEvents(streamOf('data: o', 'ne\n\nda', 'ta: two\n\n').body)) events.push(event);
  assert.deepEqual(events, [{ event: 'message', data: 'one' }, { event: 'message', data: 'two' }]);
});

test('leaving the loop early stops the network call', async () => {
  const { body, seen } = streamOf('data: one\n\n', 'data: two\n\n', 'data: three\n\n');
  for await (const _ of readEvents(body)) break;
  assert.equal(seen.cancelled, true);
});
