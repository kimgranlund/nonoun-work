// The small file that connects the kit to a gateway, here to this one. For another gateway, write one like it.

import type { Adapter } from '../adapters/shared.ts';
import { adapters as all, callProvider, targetOf } from '../call.ts';
import { wordsOf } from '../core/errors.ts';
import { withRetry } from '../core/retry.ts';
import { prepareSchema } from '../core/schema.ts';
import { Transcript } from '../core/transcript.ts';
import type { ToolCall, ToolResult } from '../core/transcript.ts';
import type { Reply, Subject } from './checks.ts';

type Options = { adapters?: Record<string, Adapter>; fetch?: typeof fetch; tries?: number };

export const ours = ({ adapters = all, fetch, tries = 4 }: Options = {}): Subject => ({
  name: 'model-gateway',
  formats: Object.keys(adapters),
  start({ prompt, tools, runTool }) {
    const schemas = new Map(tools.map(({ name, schema }) => [name, prepareSchema(schema)]));
    const sent = tools.map(({ name, description }) => ({ name, description, schema: schemas.get(name)!.sent }));
    const transcript = new Transcript();

    /** It never fails, so one tool that throws or is stopped takes no result away from the others. */
    const run = async ({ id, name, args }: ToolCall, stop?: AbortSignal): Promise<ToolResult> => {
      const problems = schemas.get(name)?.check(args) ?? [{ path: '', message: 'unknown tool' }];
      if (problems.length > 0) return { type: 'tool_result', callId: id, content: JSON.stringify(problems), isError: true };
      if (stop?.aborted) return { type: 'tool_result', callId: id, content: 'This call was not run.', isError: true };
      try {
        const stopped = () => new Promise<never>((_, reject) => stop?.addEventListener('abort', () => reject(stop.reason), { once: true }));
        return { type: 'tool_result', callId: id, content: await Promise.race([runTool(name, args), stopped()]) };
      } catch (error) {
        return { type: 'tool_result', callId: id, content: `The tool did not finish, and it may have changed something: ${wordsOf(error)}`, isError: true };
      }
    };

    return {
      async say(text, { format, address, model: id, key }, settings, stop) {
        const model = { id, adapter: format, address, keyVar: `KEY_OF_${id}`, abilities: {} };
        const target = targetOf(model, adapters);
        const usage: Reply['usage'] = [];
        const warnings: string[] = [];
        transcript.append({ role: 'user', parts: [{ type: 'text', text }] });
        for (;;) {
          const answer = await withRetry([model], async ({ signal, last }) => {
            const { messages, before } = transcript.prepare({ prompt, tools: sent }, target, { withoutReasoning: last?.kind === 'history_changed' });
            const reply = await callProvider({
              model, key, prompt, tools: sent, messages, settings: { maxOutput: 1000, ...settings }, fetch, adapters,
              signal: stop ? AbortSignal.any([signal, stop]) : signal,
            });
            return { ...reply, before };
          }, { tries, deadlineMs: 10_000, firstWaitMs: 1 });
          if (answer.usage) usage.push(answer.usage);
          warnings.push(...answer.warnings);
          transcript.append({ role: 'assistant', parts: answer.parts, raw: answer.raw, origin: target.origin, before: answer.before });
          const calls = answer.parts.filter((part) => part.type === 'tool_call');
          if (calls.length === 0) {
            return { text: answer.parts.map((part) => (part.type === 'text' ? part.text : '')).join(''), finished: true, usage, warnings };
          }
          transcript.append({ role: 'tool', parts: await Promise.all(calls.map((call) => run(call, stop))) });
        }
      },
    };
  },
});

export default ours();
