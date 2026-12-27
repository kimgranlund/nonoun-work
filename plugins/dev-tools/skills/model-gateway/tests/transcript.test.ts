import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Transcript } from '../core/transcript.ts';
import type { Answer, Origin, Target, ToolCall, ToolResult, Turn } from '../core/transcript.ts';

// Two made-up providers that differ in every rule. Real adapters pass in the same four things.
const red: Target = {
  origin: { adapter: 'red', model: 'red-1', account: 'home' },
  callId: (n) => `r${n}`,
  resultOrder: 'as-called',
  resultPlace: 'before-user-text',
};
const blue: Target = {
  origin: { adapter: 'blue', model: 'blue-1', account: 'home' },
  callId: (n) => `blue_${n}`,
  resultOrder: 'as-finished',
  resultPlace: 'own-message',
};
const sentWith = { prompt: 'Be brief.', tools: [{ name: 'look' }] };

const user = (text: string): Turn => ({ role: 'user', parts: [{ type: 'text', text }] });
const call = (id: string, name = 'look'): ToolCall => ({ type: 'tool_call', id, name, args: { name } });
const result = (callId: string, content = `result of ${callId}`): ToolResult => ({ type: 'tool_result', callId, content });
const results = (...parts: ToolResult[]): Turn => ({ role: 'tool', parts });

/** An answer with reasoning. The odd spaces and the 1.0 in `raw` would not survive reading and writing it as JSON. */
function answer(origin: Origin, before: string, text: string, ...calls: ToolCall[]): Answer {
  const parts: Answer['parts'] = [{ type: 'reasoning', summary: `why ${text}` }, { type: 'text', text }, ...calls];
  return { role: 'assistant', origin, before, parts, raw: `{ "say":"${text}",  "sign": 1.0 }` };
}

/** Asks `target` for the next answer and stores it. */
function reply(transcript: Transcript, target: Target, text: string, ...calls: ToolCall[]): void {
  transcript.append(answer(target.origin, transcript.prepare(sentWith, target).before, text, ...calls));
}

/** Three user turns with an answer of red to the first two. */
function talk(): Transcript {
  const transcript = new Transcript([user('one')]);
  reply(transcript, red, 'A');
  transcript.append(user('two'));
  reply(transcript, red, 'B');
  transcript.append(user('three'));
  return transcript;
}

/** A tool loop of red: two calls, their results in the other order, then a user turn. */
function loop(target = red): Transcript {
  const transcript = new Transcript([user('one')]);
  reply(transcript, target, 'A', call('x', 'first'), call('y', 'second'));
  transcript.append(results(result('y')));
  transcript.append(results(result('x')));
  transcript.append(user('two'));
  return transcript;
}

const rawAnswers = (messages: object[]) => messages.flatMap((message) => ('raw' in message ? [message.raw] : []));
const A = '{ "say":"A",  "sign": 1.0 }';
const B = '{ "say":"B",  "sign": 1.0 }';

test('the same origin gets the same bytes back', () => {
  const { messages, reasoningLeftOut } = talk().prepare(sentWith, red);
  assert.deepEqual(messages, [user('one'), { role: 'assistant', raw: A }, user('two'), { role: 'assistant', raw: B }, user('three')]);
  assert.equal(reasoningLeftOut, 0);
});

test('a saved transcript still gives the same bytes', () => {
  const saved = JSON.stringify(talk().turns);
  assert.deepEqual(rawAnswers(new Transcript(JSON.parse(saved)).prepare(sentWith, red).messages), [A, B]);
});

test('another origin gets neither the bytes nor the reasoning', () => {
  const { messages, reasoningLeftOut } = talk().prepare(sentWith, blue);
  const said = (text: string) => ({ role: 'assistant', parts: [{ type: 'text', text }] });
  assert.deepEqual(messages, [user('one'), said('A'), user('two'), said('B'), user('three')]);
  assert.equal(reasoningLeftOut, 0);
});

for (const [name, change] of [['adapter', { adapter: 'pink' }], ['model', { model: 'red-2' }], ['account', { account: 'work' }]] as const) {
  test(`another ${name} is another origin`, () => {
    const target = { ...red, origin: { ...red.origin, ...change } };
    assert.deepEqual(rawAnswers(talk().prepare(sentWith, target).messages), []);
  });
}

test('calls of another origin get new ids, joined with their results, in the order and place the target wants', () => {
  assert.deepEqual(loop(blue).prepare(sentWith, red).messages, [
    user('one'),
    { role: 'assistant', parts: [{ type: 'text', text: 'A' }, call('r1', 'first'), call('r2', 'second')] },
    { role: 'user', parts: [result('r1', 'result of x'), result('r2', 'result of y'), { type: 'text', text: 'two' }] },
  ]);
  assert.deepEqual(loop(red).prepare(sentWith, blue).messages, [
    user('one'),
    { role: 'assistant', parts: [{ type: 'text', text: 'A' }, call('blue_1', 'first'), call('blue_2', 'second')] },
    { role: 'tool', parts: [result('blue_2', 'result of y'), result('blue_1', 'result of x')] },
    user('two'),
  ]);
});

test('calls of the same origin keep their ids, and the order rules hold for them too', () => {
  assert.deepEqual(loop().prepare(sentWith, red).messages.slice(1), [
    { role: 'assistant', raw: A },
    { role: 'user', parts: [result('x'), result('y'), { type: 'text', text: 'two' }] },
  ]);
});

test('results that no user turn follows stay a message of their own', () => {
  const transcript = new Transcript([user('one')]);
  reply(transcript, red, 'A', call('x'));
  transcript.append(results(result('x')));
  assert.deepEqual(transcript.prepare(sentWith, red).messages.at(-1), results(result('x')));
});

test('two user turns stay two messages', () => {
  assert.deepEqual(new Transcript([user('one'), user('two')]).prepare(sentWith, red).messages, [user('one'), user('two')]);
});

test('an id that is used again in a later answer leads to its own result', () => {
  const transcript = new Transcript([user('one')]);
  for (const text of ['A', 'B']) {
    reply(transcript, blue, text, call('x'));
    transcript.append(results(result('x', `for ${text}`)));
  }
  const { messages } = transcript.prepare(sentWith, red);
  assert.deepEqual([messages[2], messages[4]], [results(result('r1', 'for A')), results(result('r2', 'for B'))]);
});

test('a new id never meets one that the target model made itself', () => {
  const transcript = new Transcript([user('one')]);
  reply(transcript, blue, 'A', call('x'));
  transcript.append(results(result('x')));
  reply(transcript, red, 'B', call('r1'));
  transcript.append(results(result('r1')));
  assert.deepEqual(transcript.prepare(sentWith, red).messages[2], results(result('r2', 'result of x')));
});

test('a new id goes past several that the target model made itself', () => {
  const transcript = new Transcript([user('one')]);
  reply(transcript, blue, 'A', call('x'));
  transcript.append(results(result('x')));
  reply(transcript, red, 'B', call('r1'), call('r2'));
  assert.deepEqual(transcript.prepare(sentWith, red).messages[2], results(result('r3', 'result of x')));
});

test('an id of another origin takes none away from the new ones', () => {
  const transcript = new Transcript([user('one')]);
  reply(transcript, blue, 'A', call('r1'));
  assert.deepEqual(transcript.prepare(sentWith, red).messages.at(-1), { role: 'tool', parts: [neverRan('r1')] });
});

const neverRan = (callId: string) => ({ type: 'tool_result', callId, content: 'This call was not run.', isError: true });

test('a call that never ran gets an error result', () => {
  const transcript = new Transcript([user('one')]);
  reply(transcript, blue, 'A', call('x'), call('y'));
  transcript.append(results(result('y')));
  assert.deepEqual(transcript.prepare(sentWith, red).messages.at(-1), { role: 'tool', parts: [neverRan('r1'), result('r2', 'result of y')] });
  assert.deepEqual(transcript.prepare(sentWith, blue).messages.at(-1), { role: 'tool', parts: [result('y'), neverRan('x')] });
});

test('an answer of nothing but reasoning is left out for another origin', () => {
  const transcript = new Transcript([user('one'), { ...answer(blue.origin, '', ''), parts: [{ type: 'reasoning' }] }]);
  assert.deepEqual(transcript.prepare(sentWith, red).messages, [user('one')]);
});

test('a change of the prompt, the tools or the history leaves out the reasoning of all kept answers', () => {
  const { turns } = talk();
  const edited = new Transcript([turns[0], turns[1], user('two, edited'), turns[3], turns[4]]);
  const shorter = new Transcript(turns.slice(2));
  const cases: [string, Transcript, { prompt: string; tools: object[] }, number][] = [
    ['prompt', talk(), { ...sentWith, prompt: 'Be long.' }, 2],
    ['tools', talk(), { ...sentWith, tools: [] }, 2],
    ['turn in the middle, also for the answer ahead of it', edited, sentWith, 2],
    ['start cut off', shorter, sentWith, 1],
  ];
  for (const [name, transcript, context, left] of cases) {
    const { messages, reasoningLeftOut } = transcript.prepare(context, red);
    assert.deepEqual(rawAnswers(messages), [], name);
    assert.doesNotMatch(JSON.stringify(messages), /why/, name);
    assert.equal(reasoningLeftOut, left, name);
  }
});

test('a change behind the last answer costs no reasoning', () => {
  const transcript = new Transcript([...talk().turns.slice(0, 4), user('another three')]);
  assert.deepEqual(rawAnswers(transcript.prepare(sentWith, red).messages), [A, B]);
});

test('an answer written after such a change keeps its reasoning', () => {
  const transcript = talk();
  const changed = { ...sentWith, prompt: 'Be long.' };
  transcript.append(answer(red.origin, transcript.prepare(changed, red).before, 'C'));
  assert.deepEqual(rawAnswers(transcript.prepare(changed, red).messages), ['{ "say":"C",  "sign": 1.0 }']);
});

test('the second try after a refused history has no reasoning, and the answer to it keeps its own', () => {
  const transcript = talk();
  const second = transcript.prepare(sentWith, red, { withoutReasoning: true });
  assert.deepEqual([rawAnswers(second.messages), second.reasoningLeftOut], [[], 2]);
  transcript.append(answer(red.origin, second.before, 'C'));
  assert.deepEqual(rawAnswers(transcript.prepare(sentWith, red).messages), ['{ "say":"C",  "sign": 1.0 }']);
});

test('answers of two models can take turns without losing anything', () => {
  const transcript = new Transcript([user('one')]);
  reply(transcript, red, 'A', call('x'));
  transcript.append(results(result('x')));
  reply(transcript, blue, 'B', call('y'));
  transcript.append(results(result('y')));
  reply(transcript, red, 'C');
  assert.deepEqual(rawAnswers(transcript.prepare(sentWith, red).messages), [A, '{ "say":"C",  "sign": 1.0 }']);
  assert.deepEqual(rawAnswers(transcript.prepare(sentWith, blue).messages), [B]);
});

test('the transcript only grows: neither the caller nor a request can change what is stored', () => {
  const transcript = new Transcript();
  const turn = { role: 'user' as const, parts: [{ type: 'text' as const, text: 'one' }] };
  transcript.append(turn);
  turn.parts[0].text = 'changed';
  assert.deepEqual(transcript.turns, [user('one')]);
  assert.throws(() => { (transcript.turns[0].parts as unknown[]).pop(); }, TypeError);
  assert.throws(() => { Object.assign(transcript.turns[0].parts[0], { text: 'changed' }); }, TypeError);
  (transcript.turns as Turn[]).pop();
  assert.equal(transcript.turns.length, 1);

  const before = JSON.stringify(loop().turns);
  const used = loop();
  used.prepare(sentWith, red);
  used.prepare(sentWith, blue);
  assert.equal(JSON.stringify(used.turns), before);
});

test('a result needs an open call in the answer right before it', () => {
  const asked = () => {
    const transcript = new Transcript([user('one')]);
    reply(transcript, red, 'A', call('x'));
    return transcript;
  };
  const noCall = /result for x: the answer right before it has no open call with this id/;
  assert.throws(() => new Transcript([results(result('x'))]), noCall);
  assert.throws(() => asked().append(results(result('z'))), /result for z/);
  assert.throws(() => asked().append(results(result('x'), result('x'))), noCall);
  const answered = asked();
  answered.append(results(result('x')));
  assert.throws(() => answered.append(results(result('x'))), noCall);
  const interrupted = asked();
  interrupted.append(user('two'));
  assert.throws(() => interrupted.append(results(result('x'))), noCall);
});

test('two calls with the same id in one answer are an error', () => {
  assert.throws(() => reply(new Transcript([user('one')]), red, 'A', call('x'), call('x')), /two calls in one answer have the same id/);
});
