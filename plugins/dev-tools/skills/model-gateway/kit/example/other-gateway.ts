// A gateway that is not ours, as a project might have one: short, for one provider, and with faults left in on purpose.
// It takes the end of a stream for the end of the answer, looks at no status, and passes over settings it does not know.

type Tool = { name: string; description: string; parameters: object };
type Options = { baseUrl: string; apiKey: string; model: string; tools: Tool[]; options?: Record<string, unknown> };

/** Sends the items, adds the answer to them, and returns its text and its calls. */
export async function ask(items: any[], { baseUrl, apiKey, model, tools, options = {} }: Options) {
  const response = await fetch(`${baseUrl}/v1/responses`, {
    method: 'POST',
    redirect: 'error',
    headers: { authorization: `Bearer ${apiKey}`, 'content-type': 'application/json' },
    body: JSON.stringify({
      model, input: items, stream: true, store: false,
      max_output_tokens: options.maxTokens,
      tools: tools.map((tool) => ({ type: 'function', strict: true, ...tool })),
    }),
  });
  let text = '';
  let usage: any;
  const calls: { id: string; name: string; args: unknown }[] = [];
  for (const line of (await response.text()).split('\n')) {
    if (!line.startsWith('data: ')) continue;
    const event = JSON.parse(line.slice('data: '.length));
    if (event.type === 'response.output_text.delta') text += event.delta;
    if (event.type === 'response.output_item.done') {
      items.push(event.item);
      if (event.item.type === 'function_call') calls.push({ id: event.item.call_id, name: event.item.name, args: JSON.parse(event.item.arguments) });
    }
    if (event.type === 'response.completed') usage = event.response.usage;
  }
  return { text, calls, usage };
}
