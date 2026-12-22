// JSON.parse keeps the last of two equal keys without a word. Refuse them, and say where they are.
export function parseInventory(source) {
  const data = JSON.parse(source);
  // The text is valid JSON from here on, so strings and punctuation are enough to follow the nesting.
  const open = [];
  let string;
  for (const [token] of source.matchAll(/"[^"\\]*(?:\\.[^"\\]*)*"|[{}[\],:]/g)) {
    const here = open.at(-1);
    if (token === '{') open.push({ keys: new Set(), at: '' });
    else if (token === '[') open.push({ at: 0 });
    else if (token === '}' || token === ']') open.pop();
    else if (token === ',' && !here.keys) here.at++;
    else if (token === ':') {
      // Compare decoded keys: "\u0069d" is "id".
      here.at = JSON.parse(string);
      if (here.keys.has(here.at))
        throw Error(`Repeated key ${JSON.stringify(here.at)} at ${open.map((o) => o.at).join('.')}`);
      here.keys.add(here.at);
    } else string = token;
  }
  return data;
}
