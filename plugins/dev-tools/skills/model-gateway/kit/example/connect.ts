// The one small file that a project writes to run the kit against its own gateway.

import type { Reply, Subject } from '../checks.ts';
import { ask } from './other-gateway.ts';

const subject: Subject = {
  name: 'other-gateway',
  formats: ['openai-responses'],
  start({ prompt, tools, runTool }) {
    const items: any[] = [{ role: 'developer', content: prompt }];
    return {
      async say(text, { address, model, key }, options) {
        const usage: Reply['usage'] = [];
        items.push({ role: 'user', content: text });
        for (;;) {
          const answer = await ask(items, {
            baseUrl: address, apiKey: key, model, options, tools: tools.map(({ schema, ...tool }) => ({ ...tool, parameters: { ...schema, additionalProperties: false } })),
          });
          if (answer.usage) {
            const { cached_tokens: cacheRead, cache_write_tokens: cacheWrite } = answer.usage.input_tokens_details;
            const { input_tokens: all, output_tokens: output, output_tokens_details: details } = answer.usage;
            usage.push({ input: all - cacheRead - cacheWrite, cacheRead, cacheWrite, output, reasoning: details.reasoning_tokens });
          }
          if (answer.calls.length === 0) return { text: answer.text, finished: true, usage, warnings: [] };
          for (const { id, name, args } of answer.calls) {
            items.push({ type: 'function_call_output', call_id: id, output: await runTool(name, args) });
          }
        }
      },
    };
  },
};

export default subject;
