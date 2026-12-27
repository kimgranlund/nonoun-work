// Reads the history out of a request body, so that one check fits all formats.

/** One line per item, in the order of the request. A call and its result share a number instead of an id. */
export function historyOf(format: string, body: string): string[] {
  const numbers = new Map<string, number>();
  return READERS[format](JSON.parse(body)).map((item) => {
    if (item.kind === 'text') return `${item.role}: ${item.text}`;
    if (item.kind === 'call') {
      if (numbers.has(item.id)) return `second call with the id ${item.id}`;
      numbers.set(item.id, numbers.size + 1);
      return `call ${numbers.get(item.id)}: ${item.name} ${JSON.stringify(item.args)}`;
    }
    return `result ${numbers.get(item.id) ?? 'without a call'}: ${item.text}`;
  });
}

type Item =
  | { kind: 'text'; role: 'user' | 'assistant'; text: string }
  | { kind: 'call'; id: string; name: string; args: unknown }
  | { kind: 'result'; id: string; text: string };

const READERS: Record<string, (body: any) => Item[]> = {
  'openai-responses': ({ input }) => input.flatMap((item: any): Item[] => {
    if (item.type === 'function_call') return [{ kind: 'call', id: item.call_id, name: item.name, args: JSON.parse(item.arguments) }];
    if (item.type === 'function_call_output') return [{ kind: 'result', id: item.call_id, text: textOf(item.output) }];
    return item.role === 'user' || item.role === 'assistant' ? [{ kind: 'text', role: item.role, text: textOf(item.content) }] : [];
  }),
  'anthropic-messages': ({ messages }) => messages.flatMap(({ role, content }: any) => blocksOf(content).flatMap((block: any): Item[] => {
    if (block.type === 'tool_use') return [{ kind: 'call', id: block.id, name: block.name, args: block.input }];
    if (block.type === 'tool_result') return [{ kind: 'result', id: block.tool_use_id, text: textOf(block.content) }];
    return block.type === 'text' ? [{ kind: 'text', role, text: block.text }] : [];
  })),
  'google-interactions': ({ input }) => input.flatMap((step: any): Item[] => {
    if (step.type === 'function_call') return [{ kind: 'call', id: step.id, name: step.name, args: step.arguments }];
    if (step.type === 'function_result') return [{ kind: 'result', id: step.call_id, text: textOf(step.result) }];
    if (step.type === 'user_input') return [{ kind: 'text', role: 'user', text: textOf(step.content) }];
    return step.type === 'model_output' ? [{ kind: 'text', role: 'assistant', text: textOf(step.content) }] : [];
  }),
};

const blocksOf = (content: any) => (typeof content === 'string' ? [{ type: 'text', text: content }] : content);
const textOf = (content: any): string => blocksOf(content).map(({ text }: any) => text).join('');
