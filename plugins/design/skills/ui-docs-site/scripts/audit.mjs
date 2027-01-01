#!/usr/bin/env node
import './node-version.mjs';
// Reads docs pages the way an agent with no browser does, and says what it would and wouldn't find.
//   node audit.mjs https://kit.example/docs/button.html [more addresses or local .html files] [--private "\\bADR-\\d+"]
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { flags } from './lib/browser.mjs';
const o = flags(process.argv.slice(2), ['private']), remote = (x) => /^https?:/.test(x), KB = (n) => `${(n / 1000).toFixed(n < 1e5 ? 1 : 0)} KB`;
const get = async (x) => { if (!remote(x)) return existsSync(x) ? { ok: true, text: readFileSync(x, 'utf8'), type: '' } : { ok: false, why: 'no such file' }; try { const r = await fetch(x, { redirect: 'follow' }); return { ok: r.ok, text: r.ok ? await r.text() : '', why: String(r.status), type: r.headers.get('content-type') ?? '' }; } catch (e) { return { ok: false, text: '', why: e.cause?.code ?? e.message }; } };
const near = (page, x) => (remote(page) ? new URL(x, page).href : join(dirname(page), x.replace(/^\//, '')));
if (!o._.length) { console.error('usage: node audit.mjs <address or file> … [--private pattern]'); process.exit(2); }
for (const page of o._) {
  const r = await get(page.split('#')[0]); console.log(`\n${page}`); if (!r.ok) { console.log(`  not read (${r.why}): try your fetch tool or a browser; this is not a finding about the site`); continue; }
  const h = r.text, say = (mark, s) => console.log(`  ${mark}  ${s}`), body = h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<template[\s\S]*?<\/template>|<svg[\s\S]*?<\/svg>|<!--[\s\S]*?-->/g, ' '), text = body.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim(), attr = (re) => re.exec(h)?.[1];
  const templates = (h.match(/<template[\s>]/g) ?? []).length;
  say('info', `${KB(h.length)} of HTML, ${text.length.toLocaleString('en-US')} characters of text`);
  if (text.length < 400) say('GAP ', `almost no text without scripts${templates ? `; ${templates} <template> elements hold content a simple reader may or may not show` : ''}`);
  if (text.length > 100000) say('GAP ', 'over 100,000 characters: many agents see only the start');
  if (/#!?\//.test(page) || (h.match(/href="#!?\//g) ?? []).length > 3) say('GAP ', 'pages live behind #/ addresses: a fetch of any of them returns this one file');
  const title = attr(/<title>([^<]*)</), h1 = /<h1[^>]*>([\s\S]*?)<\/h1>/.exec(body)?.[1].replace(/<[^>]+>/g, '').trim(); say(title ? 'ok  ' : 'GAP ', `title: ${title ?? 'none'}`); say(h1 ? 'ok  ' : 'GAP ', `h1: ${h1 ?? 'none'}`);
  const tag = (h.match(/<link\b[^>]*>/g) ?? []).find((l) => /rel=["']?alternate/.test(l) && /text\/markdown/.test(l)), md = tag && /href=["']([^"']+)/.exec(tag)?.[1];
  if (!md) say('GAP ', 'the head names no Markdown version'); else { const m = await get(near(page, md)); say(m.ok ? 'ok  ' : 'GAP ', `Markdown version: ${md}${m.ok ? `, ${KB(m.text.length)}` : `, not reachable (${m.why})`}`); }
  const by = (h.match(/<link\b[^>]*>/g) ?? []).find((l) => /rel=["']?describedby/.test(l)); say(by ? 'ok  ' : 'GAP ', by ? `described by ${/href=["']([^"']+)/.exec(by)?.[1]}` : 'the head names no file that covers the kit (rel="describedby")');
  if (remote(page)) { const u = new URL(page), places = [...new Set([new URL('/llms.txt', u).href, ...u.pathname.split('/').slice(1, 2).filter(Boolean).map((s) => new URL(`/${s}/llms.txt`, u).href)])]; const found = []; for (const x of places) { const l = await get(x); if (l.ok && !/^\s*</.test(l.text)) found.push(`${x} (${KB(l.text.length)})`); } say(found.length ? 'ok  ' : 'GAP ', found.length ? `llms.txt: ${found.join(', ')}` : `no llms.txt at ${places.join(' or ')}`); }
  const words = { props: /\b(props?|attributes?|parameters|settings)\b/i, states: /\bstates?\b/i, events: /\bevents?\b/i, keyboard: /\b(keyboard|enter|escape|tab key)\b/i, 'when to use': /\b(when to use|use (it|this) (for|when)|avoid|do not|don[’']t)\b/i, 'theme tokens': /--[a-z][\w-]+/ }; const none = Object.entries(words).filter(([, re]) => !re.test(text)).map(([k]) => k); say(none.length ? 'LOOK' : 'ok  ', none.length ? `no words found for: ${none.join(', ')} (a hint, not proof: read the page)` : 'words found for props, states, events, keyboard, use and tokens');
  for (const p of o.private ?? []) { const hits = text.match(new RegExp(p, 'g')) ?? []; say(hits.length ? 'GAP ' : 'ok  ', `private text /${p}/: ${hits.length}${hits.length ? `, such as ${[...new Set(hits)].slice(0, 3).join(', ')}` : ''}`); }
}
