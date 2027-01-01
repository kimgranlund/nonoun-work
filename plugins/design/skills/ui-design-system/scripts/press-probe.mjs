import './node-version.mjs';
// Runs press.mjs in a real browser on the offline fixture assets/press and on small pages, one for each rule.
//   node scripts/press-probe.mjs <project-with-playwright> [chromium|webkit|firefox] [part of a case's name]
// Each case names the result of every control on its page, by pointer and by keyboard. At the end, one rule after the
// other is taken out of a copy of the scripts, and the fixture must give another result for exactly that class.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createSocket } from 'node:dgram';
import { createServer } from 'node:http';
import { createServer as createTcpServer } from 'node:net';
import { networkInterfaces, tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { launch } from './drift-browser.mjs';

const [project, engine = 'chromium', only = '', ...extra] = process.argv.slice(2);
assert(
  project && !extra.length && ['chromium', 'webkit', 'firefox'].includes(engine),
  'Usage: node scripts/press-probe.mjs <project-with-playwright> [chromium|webkit|firefox] [part of a case\'s name]',
);
const scripts = fileURLToPath(new URL('.', import.meta.url));
const fixture = fileURLToPath(new URL('../assets/press', import.meta.url));
const scratch = mkdtempSync(join(tmpdir(), 'press-probe-'));

function run(folder, args, from = scripts) {
  return new Promise((done) => {
    const command = [join(from, 'press.mjs'), ...args, '--playwright', resolve(project), '--engine', engine];
    const child = spawn(process.execPath, command, { cwd: folder, timeout: 400000 });
    let output = '';
    for (const stream of [child.stdout, child.stderr]) stream.on('data', (data) => (output += data));
    child.on('close', (code) => done({ code, output }));
  });
}
// { id: { pointer: 'class: reason', keyboard: ... } }, and the lines about no control.
function results(output) {
  const found = {};
  for (const line of output.split('\n')) {
    const [, label, text] = line.match(/^ {2}(nothing changed|refuses|not tried|no verdict|illustration only|reacted) +(.+)$/) ?? [];
    if (!label) continue;
    const id = text.match(/^\d+\. .*?<[\w-]+ id="([^"]+)"/)?.[1] ?? 'page';
    const [, hows, why] = text.match(/, (pointer and keyboard|pointer|keyboard|every input)(?:: (.*))?$/) ?? text.match(/, (pointer|keyboard)(?:: (.*))$/);
    for (const how of hows.split(' and ')) (found[id] ??= {})[how] = why ? `${label}: ${why}` : label;
  }
  return found;
}
// An expected result is the start of the real one; "=" at its end asks for all of it.
function same(found, expected) {
  assert.deepEqual(Object.keys(found).sort(), Object.keys(expected).sort());
  for (const [id, wanted] of Object.entries(expected)) {
    const [pointer, keyboard = pointer] = [wanted].flat();
    for (const [how, want] of Object.entries(id === 'page' ? { 'every input': pointer } : { pointer, keyboard })) {
      const got = found[id][how];
      assert(want.endsWith('=') ? got === want.slice(0, -1) : got?.startsWith(want), `${id}, ${how}: "${got}", not "${want}"`);
    }
  }
}

const DEAD = 'nothing changed=';
const CHANGED = ['reacted: the page changed at ', 'reacted: Enter: the page changed at '];
const UNFOCUSED = 'nothing changed: it does not take the focus';
// Firefox does not name an address that a script goes to and no request is made for.
const LEFT = (address) => ['', 'Enter: '].map((key) => `reacted: ${key}${engine === 'firefox' ? 'the page is about to be left' : `leads to ${address} (blocked)`}=`);
const press = "this.ariaPressed = this.ariaPressed !== 'true'";
const page = (body, style = '') => `<!doctype html><html lang="en"><meta charset="utf-8"><title>Page</title><style>${style}</style><body>${body}</body></html>`;
const by = (id, event, code) => `<script>document.getElementById('${id}').on${event} = ${code}</script>`;

// [what is tried, the page, the result of each control, the exit code, more arguments, a check of the whole output]
const cases = [
  [
    'what counts as a control',
    page(
      `<a id="a" href="#">a</a> <a id="anchor">not one <button id="inner">i</button></a> <button id="button">b</button> <input id="input"> <input id="secret" type="hidden">
      <select id="select"><option>one<option>two</select> <textarea id="textarea"></textarea>
      <details><summary id="summary">more</summary>text</details> <p id="editable" contenteditable>e</p> <p id="fixed" contenteditable="false">f</p>
      <b id="onclick" onclick="0">o</b> <i id="hand">h <u id="inherits">not one</u></i>
      <input id="i-button" type="button" value="b"> <input id="i-submit" type="submit"> <input id="i-reset" type="reset"> <input id="i-image" type="image" width="20" height="20">
      <b id="wrapper" role="button">w <u id="focusable" tabindex="-1">wide enough to be hit</u></b> <div tabindex="-1"><b id="wrapped" role="button">w</b></div>
      <span id="shadowed" role="button"></span> <button id="named" aria-label="Close">x</button>
      <label id="label" for="input">not one</label>
      <span id="card"><button id="within">w</button></span> <button id="holder"><i id="icon">i</i></button>
      ${'button link checkbox switch radio tab menuitem menuitemcheckbox menuitemradio option treeitem combobox textbox searchbox slider spinbutton'
        .split(' ')
        .map((role) => `<b id="r-${role}" role="${role}">${role}</b>`)
        .join('\n')}
      <b id="r-heading" role="heading">not one</b><div id="host"></div>
      <script>document.getElementById('host').attachShadow({ mode: 'open' }).innerHTML = '<button id="shadow">s</button>'
      document.getElementById('shadowed').attachShadow({ mode: 'open' }).innerHTML = 'only text'</script>`,
      '#hand, #label, #card, #icon { cursor: pointer } #a { cursor: default }',
    ),
    {
      a: DEAD,
      inner: DEAD,
      'i-button': DEAD,
      'i-submit': DEAD,
      'i-reset': DEAD,
      'i-image': DEAD,
      wrapper: [DEAD, UNFOCUSED],
      wrapped: [DEAD, UNFOCUSED],
      shadowed: [DEAD, UNFOCUSED],
      named: DEAD,
      button: DEAD,
      input: ['reacted: the browser takes the press=', 'reacted: 1: the page changed at <input id="input">='],
      select: ['reacted: the browser takes the press=', 'reacted: ArrowDown: the browser takes the press='],
      textarea: ['reacted: the browser takes the press=', 'reacted: 1: the page changed at '],
      summary: ['reacted: the page changed at <details open="">=', 'reacted: Enter: the page changed at <details open="">='],
      editable: ['reacted: the browser takes the press=', 'reacted: 1: the page changed at '],
      ...Object.fromEntries(
        ['onclick', 'hand', ...'button link checkbox switch radio tab menuitem menuitemcheckbox menuitemradio option treeitem combobox textbox searchbox slider spinbutton'.split(' ').map((r) => `r-${r}`)].map(
          (id) => [id, [DEAD, UNFOCUSED]],
        ),
      ),
      within: DEAD,
      holder: DEAD,
      shadow: DEAD,
    },
    1,
    [],
    (output) => {
      assert.match(output, /button "Close" <button id="named"/);
      assert.match(output, /button "b" <button id="button"/);
      assert.match(output, /input "not one" <input id="input"/);
    },
  ],
  [
    'what counts as a reaction',
    page(
      `<button id="attribute" onclick="${press}">a</button> <button id="text">t</button> <p id="out">old</p>
      <button id="state" onclick="box.indeterminate = true">s</button> <button id="ticks" onclick="box.checked = true">k</button>
      <button id="writes" onclick="field.value = 'x'">w</button> <span hidden><input id="box" type="checkbox"><input id="field"></span>
      <button id="focus" onclick="other.focus()">f</button> <p id="other" tabindex="-1">other</p>
      <button id="tree" popovertarget="pop">p</button> <div id="pop" popover>popover</div>
      <button id="adds" onclick="document.body.append('more', document.createElement('hr'))">n</button>
      <button id="root" onclick="document.documentElement.dataset.theme = 'dark'">r</button>
      <button id="late" onclick="setTimeout(() => (late.title = 'x'), 500)">l</button>
      <button id="brief" onclick="this.title = 'x'; setTimeout(() => this.removeAttribute('title'), 300)">b</button>
      <button id="address" onclick="history.pushState(0, '', '?a')">u</button>
      <button id="scrolls" onclick="box2.scrollTop = 50">s</button> <div id="box2" style="height: 40px; overflow: hidden"><p style="height: 400px"></p></div>
      <button id="sideways" onclick="box3.scrollLeft = 50">s</button> <div id="box3" style="width: 40px; overflow: hidden"><p style="width: 400px"></p></div>`
        + by('text', 'click', "() => (out.firstChild.data = 'new')"),
    ),
    {
      attribute: CHANGED,
      text: ['reacted: the page changed at <p id="out">=', 'reacted: Enter: the page changed at <p id="out">='],
      state: ['reacted: the page changed at <input id="box" type="checkbox">=', 'reacted: Enter: the page changed at '],
      ticks: ['reacted: the page changed at <input id="box" type="checkbox">=', 'reacted: Enter: the page changed at '],
      writes: ['reacted: the page changed at <input id="field">=', 'reacted: Enter: the page changed at '],
      focus: ['reacted: the focus moved to <p id="other" tabindex="-1">=', 'reacted: Enter: the focus moved to '],
      tree: ['reacted: the accessibility tree changed=', 'reacted: Enter: the accessibility tree changed='],
      adds: CHANGED,
      root: ['reacted: the page changed at <html ', 'reacted: Enter: the page changed at <html '],
      late: CHANGED,
      brief: CHANGED,
      address: ['reacted: the address changed to ', 'reacted: Enter: the address changed to '],
      scrolls: ['reacted: the page scrolled=', 'reacted: Enter: the page scrolled='],
      sideways: ['reacted: the page scrolled=', 'reacted: Enter: the page scrolled='],
    },
    0,
  ],
  [
    'what counts as none',
    page(
      `<div style="position: fixed; inset: 0 0 auto; height: 60px; background: #eee">a header</div> <input id="first" autofocus> <button id="hover" onpointerenter="this.title = 'over'">h</button>
      <button id="passing" onmousedown="this.dataset.pressed = 1" onfocus="this.dataset.focused = 1" onclick="this.dataset.hovered = 1">p</button>
      <a id="nowhere" href="#nowhere-to-be-found">n</a>
      <a id="void" href="javascript:void 0">v</a> <button id="head" onclick="document.head.append(document.createElement('style'))">e</button>
      <p style="height: 3000px"></p><a id="bare" href="#">b</a> <b id="space" role="button" tabindex="0">s</b> <b id="arrow" role="slider" tabindex="0">a</b>
      <p style="height: 3000px"></p><script>print(); alert('loaded')</script>`,
      'body { padding-top: 80px } html { scroll-behavior: smooth } button:hover, button:focus { background: red }',
    ),
    {
      first: ['reacted: the browser takes the press=', 'reacted: 1: the page changed at '],
      hover: DEAD,
      passing: DEAD,
      nowhere: DEAD,
      void: DEAD,
      head: DEAD,
      bare: DEAD,
      space: DEAD,
      arrow: DEAD,
    },
    1,
  ],
  [
    'keys',
    page(
      `<p id="check" tabindex="0" role="checkbox">c</p> <p id="switch" tabindex="0" role="switch">s</p> <p id="radio" tabindex="0" role="radio">r</p>
      <p id="spin" tabindex="0" role="spinbutton">n</p> <p id="combo" tabindex="0" role="combobox">o</p> <p id="tab" tabindex="0" role="tab">t</p>
      <p id="link" tabindex="0" role="link">l</p> <a id="a" href="#a2">a</a> <i id="a2">a2</i>
      <input id="range" type="range"> <input id="top" type="range" value="100">
      <input id="box" type="checkbox"> <input id="full" value="x" maxlength="1"> <input id="date" type="date"> <input id="color" type="color">
      <input id="time" type="time"> <input id="month" type="month"> <input id="week" type="week"> <input id="local" type="datetime-local">
      <input id="number" type="number"> <input id="group1" type="radio" name="g" checked> <input id="group2" type="radio" name="g">
      <script>for (const el of document.querySelectorAll('p')) el.onkeydown = (event) => { el.title = event.code }</script>`,
    ),
    {
      check: [DEAD, 'reacted: Space: '],
      switch: [DEAD, 'reacted: Space: '],
      radio: [DEAD, 'reacted: Space: '],
      spin: [DEAD, 'reacted: ArrowUp: '],
      combo: [DEAD, 'reacted: ArrowDown: '],
      tab: [DEAD, 'reacted: Enter: '],
      link: [DEAD, 'reacted: Enter: '],
      a: ['reacted: the address changed to ', 'reacted: Enter: the address changed to '],
      range: ['reacted: the page changed at ', 'reacted: ArrowRight: '],
      top: ['reacted: the page changed at ', 'reacted: ArrowLeft: '],
      box: ['reacted: the page changed at ', 'reacted: Space: '],
      full: ['reacted: the browser takes the press=', 'reacted: '], // WebKit writes over the text
      date: ['reacted: the browser takes the press=', 'reacted: ArrowDown: the browser takes the press='],
      color: ['reacted: the browser takes the press=', 'reacted: ArrowDown: the browser takes the press='],
      time: ['reacted: the browser takes the press=', 'reacted: ArrowDown: the browser takes the press='],
      month: ['reacted: the browser takes the press=', 'reacted: ArrowDown: the browser takes the press='],
      week: ['reacted: the browser takes the press=', 'reacted: ArrowDown: the browser takes the press='],
      local: ['reacted: the browser takes the press=', 'reacted: ArrowDown: the browser takes the press='],
      number: ['reacted: the browser takes the press=', 'reacted: 1: '],
      group1: ['no verdict: checked: it is chosen already=', 'reacted: ArrowDown: '],
      group2: ['reacted: the page changed at ', 'reacted: Space: '],
    },
    1,
  ],
  [
    'only one key, or only one input',
    page(
      `<b id="space" role="button" tabindex="0">s</b> <b id="arrow" role="radio" tabindex="0">a</b> <b id="pointer" role="button" tabindex="0" onclick="this.title = 1">p</b>
      <b id="keys" role="button" tabindex="0">k</b> <b id="menu" role="combobox" tabindex="0">m</b> <b id="down" role="spinbutton" tabindex="0">d</b>
      <b id="leftwards" role="slider" tabindex="0" class="thumb" onmousedown="drag(this, -1)"></b> <b id="rightwards" role="slider" tabindex="0" class="thumb" onmousedown="drag(this, 1)"></b>
      <script>const drag = (thumb, way) => { const from = event.clientX; document.onmousemove = (move) => { if ((move.clientX - from) * way > 30) thumb.title = 'moved' }; document.onmouseup = () => (document.onmousemove = null) }</script>
      <select id="closed" onmousedown="event.preventDefault()"><option>1</select> <a id="spaced" href="#">a</a>`
        + by('spaced', 'keydown', "(event) => { if (event.key === ' ') event.target.title = 1 }")
        + by('space', 'keydown', "(event) => { if (event.key === ' ') event.target.title = 1 }")
        + by('arrow', 'keydown', "(event) => { if (event.key === 'ArrowDown') event.target.title = 1 }")
        + by('keys', 'keydown', "(event) => { if (event.key === 'Enter') event.target.title = 1 }")
        + by('menu', 'keydown', "(event) => { if (event.key === ' ') event.target.title = 1 }")
        + by('down', 'keydown', "(event) => { if (event.key === 'ArrowDown') event.target.title = 1 }"),
      '.thumb { display: inline-block; width: 16px; height: 16px }',
    ),
    {
      leftwards: ['reacted: the page changed at ', DEAD],
      rightwards: ['reacted: the page changed at ', DEAD],
      space: [DEAD, 'reacted: Space: '],
      arrow: [DEAD, 'reacted: ArrowDown: '],
      pointer: ['reacted: the page changed at ', DEAD],
      keys: [DEAD, 'reacted: Enter: '],
      menu: [DEAD, 'reacted: Space: '],
      down: [DEAD, 'reacted: ArrowDown: '],
      closed: [DEAD, 'reacted: ArrowDown: the browser takes the press='],
      spaced: DEAD, // Space is no key for a link
    },
    1,
  ],
  [
    'not available, and whether it shows',
    page(
      `<fieldset disabled><button id="fieldset">f</button></fieldset>
      <button id="aria" class="fancy" aria-disabled="true">a</button> <button id="aria-off" aria-disabled="false" data-tips-disabled>o</button> <button id="data" data-disabled>d</button>
      <div inert><button id="inert">i</button></div> <input id="readonly" readonly> <b id="aria-readonly" role="textbox" tabindex="0" aria-readonly="true">r</b>
      <button id="own" class="own" disabled>w</button> <button id="cursor" class="cursor" disabled>c</button> <button id="slow" class="slow" disabled>s</button>
      <p class="dim" aria-disabled="true"><button id="dim">m</button></p> <button id="class" aria-disabled="true" class="is-disabled">k</button>
      <button id="mark" aria-disabled="true">b</button> <button id="after" aria-disabled="true">a</button>
      <p class="part-disabled" aria-disabled="true"><button id="around">a</button></p> <button id="part" aria-disabled="true"><i class="part-disabled">p</i></button>
      <button id="later" aria-disabled="true" style="opacity: .5">l</button> <i class="endless">endless</i> <button id="child" aria-disabled="true"><i>x</i></button>
      <button id="works" aria-disabled="true" onclick="this.title = 'x'">x</button>
      <select id="picker" disabled><option>1</select>
      <script>new MutationObserver(() => setTimeout(() => (later.style.opacity = 1), 20)).observe(later, { attributeFilter: ['aria-disabled'] })</script>`,
      `button, input, select { color: #000 !important; background: #fff !important; border: 1px solid #000 !important; opacity: 1 }
      .own:disabled { opacity: .5 } .cursor:disabled { cursor: not-allowed; pointer-events: none; user-select: none } .slow { transition: opacity 1s 1s } .slow:disabled { opacity: .5 }
      .dim[aria-disabled=true] { opacity: .5 } .is-disabled { opacity: .5 } #mark[aria-disabled=true]::before, #after[aria-disabled=true]::after { content: "x"; position: absolute }
      .fancy { letter-spacing: 1px } .part-disabled { opacity: .5 } .endless { animation: turn 9s infinite } @keyframes turn { to { rotate: 1turn } } #child[aria-disabled=true] i { opacity: .5 }`,
    ),
    {
      fieldset: 'refuses: disabled, and it looks the same without that=',
      aria: 'refuses: aria-disabled, ',
      'aria-off': DEAD,
      data: 'refuses: data-disabled, ',
      inert: 'refuses: inert, ',
      readonly: ['reacted: the browser takes the press=', 'refuses: readonly, '],
      'aria-readonly': 'refuses: aria-readonly, ',
      own: 'no verdict: disabled, and it shows=',
      cursor: 'refuses: disabled, ',
      slow: 'no verdict: disabled, ',
      dim: 'no verdict: aria-disabled, ',
      class: 'no verdict: aria-disabled, ',
      mark: 'no verdict: aria-disabled, ',
      after: 'no verdict: aria-disabled, ',
      around: 'no verdict: aria-disabled, ',
      part: 'no verdict: aria-disabled, ',
      later: 'no verdict: aria-disabled, ',
      child: 'no verdict: aria-disabled, ',
      works: CHANGED,
      picker: 'refuses: disabled, ',
    },
    1,
  ],
  [
    'chosen already, marked, and out of reach',
    page(
      `<b id="radio" role="radio" aria-checked="true" tabindex="0">r</b> <b id="tab" role="tab" aria-selected="true" tabindex="0">t</b> <b id="ticked" role="checkbox" aria-checked="true" tabindex="0">k</b>
      <a id="current" href="#" aria-current="page">c</a> <a id="other" href="#" aria-current="false">o</a>
      <button id="own" data-illustration>o</button> <button id="wrong" data-illustration onclick="${press}">w</button>
      <span style="position: relative"><button id="covered">c</button><i id="over" style="position: absolute; inset: 0"></i></span>
      <a id="skip" href="#" style="position: absolute; left: -9999px">skip</a> <a id="tiny" href="#" style="position: absolute; width: 1px; height: 1px; overflow: hidden">tiny</a>
      <input id="custom" type="checkbox" style="position: absolute; width: 1px; height: 1px"><label for="custom" hidden>hidden</label><label for="custom">custom</label>
      <button id="gone" hidden>g</button> <button id="unseen" style="visibility: hidden">u</button> <iframe srcdoc="<button>f</button>"></iframe>`,
    ),
    {
      radio: 'no verdict: aria-checked: it is chosen already=',
      tab: 'no verdict: aria-selected: ',
      ticked: DEAD,
      current: 'no verdict: aria-current: ',
      other: DEAD,
      own: 'illustration only: marked in the page=',
      wrong: CHANGED,
      covered: ['nothing changed: the pointer meets <i id="over"', DEAD],
      skip: ['no verdict: out of sight until it has the focus=', DEAD],
      tiny: ['no verdict: out of sight until it has the focus=', DEAD],
      custom: ['reacted: the page changed at <input id="custom" type="checkbox"', 'reacted: Space: '],
    },
    1,
    [],
    (output) => {
      assert.match(output, /^Not looked at: 2 hidden controls, 1 frames, .* any width but 1280 px,$/m);
      assert.match(output, /id="wrong" data-illustration="" onclick="[^>]*…, pointer/); // a long tag is cut
      assert.match(output, /id="wrong".*; it is marked as an illustration$/m);
    },
  ],
  [
    'what leaves the page',
    page(
      `<a id="mail" href="mailto:a@example.org">m</a> <a id="stopped" href="mailto:b@example.org" onclick="event.preventDefault()">s</a> <a id="secure" href="https://example.org/x">h</a> <button id="clicks" onclick="stopped.click()">c</button>
      <a id="data" href="data:text/plain,x" download="x.txt">d</a>
      <button id="copy">c</button> <button id="item">i</button> <button id="old" onclick="document.execCommand('copy')">o</button> <button id="cut" onclick="document.execCommand('cut')">x</button>
      <svg width="50" height="20"><a id="drawing" href="?y"><rect width="50" height="20" /></a></svg> <button id="print" onclick="print()">p</button>
      <button id="bold" onclick="document.execCommand('bold')">b</button>
      <button id="alert" onclick="alert('hello')">a</button> <input id="file" type="file"> <button id="window" onclick="window.open('about:blank')">w</button>
      <button id="made">k</button> <button id="saved">v</button> <button id="blob">l</button> <a id="self" href="?x=1">q</a>
      <form><button id="send">s</button></form>
      <button id="href" onclick="location.href = 'mailto:c@example.org'">1</button> <button id="assign" onclick="location.assign('tel:+100')">2</button>
      <button id="opens" onclick="window.open('mailto:d@example.org')">3</button>
      <form action="mailto:e@example.org"><button id="writes">4</button> <button id="other" formaction="mailto:f@example.org">5</button></form>
      <form id="unsent" action="mailto:g@example.org" onsubmit="event.preventDefault()"><button id="holds">6</button></form> <button id="submits" onclick="unsent.submit()">7</button>
      <form action="javascript:void 0"><button id="script">8</button></form> <form id="plain"></form> <button id="sends" onclick="plain.submit()">9</button>
      <form id="asked" action="mailto:h@example.org"></form> <button id="requests" onclick="asked.requestSubmit()">10</button>
      <button id="back" onclick="history.back()">12</button> <button id="back-by" onclick="history.go(-1)">13</button> <button id="again" onclick="history.go(0)">14</button> <button id="forth" onclick="history.go(1)">15</button>
      <button id="full" onclick="document.documentElement.requestFullscreen()">16</button> <button id="closes" onclick="window.close()">17</button>
      <button id="stays" onclick="window.onbeforeunload = () => void fetch('/after'); location.href = 'mailto:i@example.org'">11</button>`
        + by('copy', 'click', "() => navigator.clipboard.writeText('x')")
        + by('item', 'click', '() => navigator.clipboard.write([])')
        + by('blob', 'click', "() => (location.href = URL.createObjectURL(new Blob(['x'], { type: 'application/octet-stream' })))")
        + by('made', 'click', "() => Object.assign(document.createElement('a'), { href: 'data:,x', download: 'x.txt' }).click()")
        + by('saved', 'click', "() => { const a = Object.assign(document.createElement('a'), { href: 'data:,x', download: 'x.txt', hidden: true }); setTimeout(() => a.remove()); document.body.append(a); a.click() }"),
    ),
    {
      mail: ['reacted: leads to mailto:a@example.org (blocked)=', 'reacted: Enter: leads to mailto:'],
      stopped: DEAD,
      clicks: DEAD,
      secure: ['reacted: asks for GET https://example.org/x (blocked)=', 'reacted: Enter: asks for GET https://example.org/x (blocked)='],
      data: ['reacted: downloads data:text/plain,x (blocked)=', 'reacted: Enter: downloads data:'],
      copy: ['reacted: writes to the clipboard (blocked)=', 'reacted: Enter: writes to the clipboard (blocked)='],
      item: ['reacted: writes to the clipboard (blocked)=', 'reacted: Enter: writes to the clipboard (blocked)='],
      old: ['reacted: writes to the clipboard (blocked)=', 'reacted: Enter: writes to the clipboard (blocked)='],
      cut: ['reacted: writes to the clipboard (blocked)=', 'reacted: Enter: writes to the clipboard (blocked)='],
      drawing: ['reacted: asks for GET file:///', 'reacted: Enter: asks for GET file:///'],
      print: ['reacted: prints (blocked)=', 'reacted: Enter: prints (blocked)='],
      bold: DEAD,
      alert: ['reacted: shows a message: hello=', 'reacted: Enter: shows a message: hello='],
      file: ['reacted: opens a file dialog (blocked)=', 'reacted: Enter: opens a file dialog (blocked)='],
      window: ['reacted: opens a window=', 'reacted: Enter: opens a window='],
      made: ['reacted: downloads data:,x (blocked)=', 'reacted: Enter: downloads data:,x (blocked)='],
      saved: ['reacted: downloads data:,x (blocked)=', 'reacted: Enter: downloads data:,x (blocked)='],
      blob: engine === 'chromium' ? ['reacted: downloads ', 'reacted: Enter: downloads '] : ['reacted: ', 'reacted: Enter: '], // a request in WebKit
      href: LEFT('mailto:c@example.org'),
      assign: LEFT('tel:+100'),
      opens: ['reacted: leads to mailto:d@example.org (blocked)=', 'reacted: Enter: leads to mailto:d@example.org (blocked)='],
      writes: ['reacted: leads to mailto:e@example.org (blocked)=', 'reacted: Enter: leads to mailto:e@example.org (blocked)='],
      other: ['reacted: leads to mailto:f@example.org (blocked)=', 'reacted: Enter: leads to mailto:f@example.org (blocked)='],
      requests: ['reacted: leads to mailto:h@example.org (blocked)=', 'reacted: Enter: leads to mailto:h@example.org (blocked)='],
      stays: engine === 'firefox' ? ['reacted: ', 'reacted: Enter: '] : LEFT('mailto:i@example.org'), // stopped before the page hears that it is left
      holds: DEAD,
      back: ['reacted: goes back in the history (blocked)=', 'reacted: Enter: goes back in the history (blocked)='],
      'back-by': ['reacted: goes back in the history (blocked)=', 'reacted: Enter: goes back in the history (blocked)='],
      again: ['reacted: asks for GET file:///', 'reacted: Enter: asks for GET file:///'],
      forth: DEAD,
      full: ['reacted: fills the screen=', 'reacted: Enter: fills the screen='],
      closes: engine === 'firefox' ? ['reacted: closes the page=', 'reacted: Enter: closes the page='] : DEAD, // the others do not let it
      submits: ['reacted: leads to mailto:g@example.org (blocked)=', 'reacted: Enter: leads to mailto:g@example.org (blocked)='],
      script: DEAD,
      sends: ['reacted: asks for GET file:///', 'reacted: Enter: asks for GET file:///'],
      self: ['reacted: asks for GET file:///', 'reacted: Enter: asks for GET file:///'],
      send: ['reacted: asks for GET file:///', 'reacted: Enter: asks for GET file:///'],
    },
    1,
    [],
    (output) => engine === 'chromium' && assert.match(output, /pointer: downloads \S+, which the page made itself$/m),
  ],
  [
    'a page that changes by itself',
    page(
      `<p id="clock">0</p> <p id="fast">0</p> <p id="blinks">b</p> <button id="dead">d</button> <button id="works" onclick="${press}">w</button>
      <script>setInterval(() => (clock.firstChild.data = Date.now()), 1000); setInterval(() => (fast.firstChild.data = Math.random()), 20)
      setInterval(() => { const old = document.getElementById('comes'); if (old) old.remove(); else document.body.append(Object.assign(document.createElement('i'), { id: 'comes' })) }, 20)</script>`,
      '#blinks { animation: blink 1s infinite step-end } @keyframes blink { 50% { visibility: hidden } }',
    ),
    { dead: DEAD, works: CHANGED },
    1,
    [],
    (output) => {
      assert.match(output, /4 things that change without a press, such as <(p id="(clock|fast)|i id="comes)">$/m);
      assert.match(output, /: the accessibility tree was not compared, because it changes without a press$/m);
    },
  ],
  [
    'a clock beside a popover',
    page(`<p id="clock">0</p> <button id="dead">d</button> <button id="tree" popovertarget="pop">p</button> <div id="pop" popover>popover</div>
      <script>setInterval(() => (clock.firstChild.data = Date.now()), 300)</script>`),
    { dead: DEAD, tree: ['reacted: the accessibility tree changed=', 'reacted: Enter: the accessibility tree changed='] },
    1,
    [],
    (output) => assert.match(output, /: names and texts of the accessibility tree were not compared, because some change without a press$/m),
  ],
  [
    'a control that is not there the second time',
    page(`<script>document.write(localStorage.x, '<button id="b">' + Math.random() + '</button><button id="role" role="r' + Math.random() + '">r</button>')</script>`),
    { b: 'not tried: it was not there when the page was opened again=', role: 'not tried: it was not there when the page was opened again=' },
    1,
  ],
  [
    'a control that starts a change that does not end',
    page(`<button id="b" onpointerenter="setInterval(() => (this.title = Math.random()), 20)">b</button>`),
    { b: ['not tried: it still changes after 3000 ms=', DEAD] },
    1,
    ['--timeout', '3000'],
  ],
  ['a page without a control', page('<p>nothing</p>', 'html { cursor: pointer }'), { page: 'not tried: no control found=' }, 1, [], (output) => assert.match(output, /the page, every input: no control/)],
  ['another mark', page('<button id="b" class="drawn">b</button>'), { b: 'illustration only: ' }, 0, ['--mark', '.drawn']],
  ['a narrow page', page('<button id="b" onclick="innerWidth === 500 && (this.title = 1)">b</button>'), { b: CHANGED }, 0, ['--width', '500'], (output) => assert.match(output, /any width but 500 px/)],
  ['a longer wait', page('<button id="b" onclick="setTimeout(() => (this.title = 1), 1800)">b</button>'), { b: CHANGED }, 0, ['--wait', '2500']],
];

const guide = {
  show: DEAD,
  undo: 'refuses: disabled, and it looks the same without that=',
  redo: 'no verdict: disabled, and it shows=',
  like: CHANGED,
  drawn: 'illustration only: marked in the page=',
  docs: ['reacted: asks for GET file:///', 'reacted: Enter: asks for GET file:///'],
};
// One rule out of the scripts: the file, the rule, what stands there instead, the controls of the fixture that change.
const removals = [
  ['nothing changed', 'press-core.mjs', "return ['nothing changed', why]", "return ['reacted', why]", ['show']],
  ['reacted', 'press-core.mjs', "if (reacted) return ['reacted'", "if (false) return ['reacted'", ['docs', 'like']],
  ['refuses', 'press-core.mjs', 'if (control.says)', 'if (false)', ['redo', 'undo']],
  ['refuses, by its look', 'press-page.mjs', 'return looks(control) === before', 'return false', ['undo']],
  ['illustration only', 'press-core.mjs', 'if (control.marked) return', 'if (false) return', ['drawn']],
  ['blocking', 'press.mjs', "event(`asks for ${request}`)", 'void request', ['docs']],
];

// Only the scripted downloads case points to this TLS port.
const farHits = [];
// Counts the connections to an https address.
const far = createTcpServer((socket) => {
  farHits.push('/out/far');
  socket.on('error', () => {}).end();
});
// Counts the datagrams of WebRTC and WebTransport.
let datagrams = 0;
const secondHits = [];
const second = createServer();
const udp = createSocket('udp4').on('message', () => datagrams++);
// An address of this machine that is not the loopback one. The server gets a second port there.
const own = Object.values(networkInterfaces()).flat().find(({ internal, family }) => !internal && family === 'IPv4')?.address;
const serve = (hits) => (request, response) => {
  const location = (path) => `http://127.0.0.1:${request.socket.localPort}${path}`;
  hits.push(request.url);
  if (request.url === '/never') return;
  if (request.url === '/gone') response.statusCode = 404;
  if (request.url === '/file' || request.url.startsWith('/out/')) response.setHeader('content-disposition', 'attachment; filename="file.txt"');
  else response.setHeader('content-type', 'text/html');
  const small = (address) =>
    page(`<button id="b" onclick="out.firstChild.data = 'pressed'">b</button> <p id="out">old</p><script>fetch('${address}').then(() => (out.firstChild.data = 'loaded'))</script>`);
  const once = page(hits.filter((url) => url === '/once').length === 1 ? '<button id="b">b</button>' : '');
  const sockets = page(`<button id="opens">o</button> <button id="dead">d</button>
    <script>const connect = (path) => new WebSocket('ws://' + location.host + path); opens.onclick = () => connect('/connect?a'); connect('/again'); setInterval(() => connect('/again'), 700)</script>`);
  const stops = page(`<a id="saves" href="/export" download onclick="event.stopPropagation()">1</a> <a id="now" href="/export" download onclick="event.stopImmediatePropagation()">2</a>
    <a id="old" href="/export" download onclick="event.cancelBubble = true">3</a> <a id="open" href="/export" download onclick="event.cancelBubble = false">4</a>
    <a id="mail" href="mailto:a@example.org" onclick="event.stopPropagation()">5</a>
    <form action="mailto:b@example.org" onsubmit="event.stopPropagation()"><button id="sends">6</button></form>
    <a id="keeps" href="mailto:c@example.org" onclick="event.stopPropagation(); event.preventDefault()">7</a> <a id="first" href="mailto:d@example.org" onclick="event.preventDefault(); event.stopPropagation()">8</a>
    <button id="made" onclick="Object.assign(document.createElement('a'), { href: '/export', download: '' }).dispatchEvent(new MouseEvent('click'))">9</button>
    <button id="told">10</button> <button id="own" onclick="document.dispatchEvent(new Event('submit'))">11</button>
    <a id="stays" href="/left" onclick="event.stopPropagation(); event.preventDefault()">12</a> <a id="returns" href="mailto:e@example.org" onclick="event.cancelBubble = false; return false">13</a>
    <button id="passes" onclick="first.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }))">14</button>
    <button id="other" onclick="document.dispatchEvent(new Event('other'))">15</button> <button id="goes" onclick="event.stopPropagation(); this.title = 'x'">19</button> <button id="reads" onclick="if (event.cancelBubble === false) this.title = 'x'">16</button>
    <p id="row" onclick="this.title = 'x'"><button id="inside" onclick="event.stopPropagation()">17</button> <button id="within" onclick="event.cancelBubble = true">18</button></p>
    <script>document.addEventListener('other', (event) => { event.stopPropagation(); other.title = 'x' }); told.onclick = () => { const a = Object.assign(document.createElement('a'), { href: '/export' }); a.addEventListener('told', () => (told.title = 'x')); a.dispatchEvent(new Event('told')) }
    document.addEventListener('submit', (event) => { if (event.target !== document) return; event.stopPropagation(); own.title = 'x' })</script>`);
  const svg = (id, rest) => `<svg width="40" height="20"><a id="${id}" ${rest}><rect width="40" height="20" /></a></svg>`;
  const links = page(`${svg('svg', 'href="/export" download')} ${svg('svg-stop', 'href="/export" download onclick="event.stopPropagation()"')}
    ${svg('svg-mail', 'href="mailto:a@example.org"')} ${svg('svg-mail-stop', 'href="mailto:b@example.org" onclick="event.stopPropagation()"')} ${svg('xlink', 'xlink:href="mailto:c@example.org"')}
    <map name="m" hidden><area class="saves" href="/export" download> <area class="stops" href="/export" download onclick="event.stopPropagation()"></map>
    <button id="area" onclick="document.querySelector('.saves').click()">1</button> <button id="area-stop" onclick="document.querySelector('.stops').click()">2</button>
    <button id="lost-area" onclick="Object.assign(document.createElement('area'), { href: '/export', download: '' }).click()">3</button> <button id="lost-svg">4</button> <button id="lost-none">5</button>
    <a id="bad" href="http://[">6</a> <div id="shut" role="button"></div> <div id="kept" role="button" onclick="event.preventDefault()"></div>
    <div id="leaks" role="button"><template shadowrootmode="closed"><a href="/leak" download style="display: block">7</a></template></div>
    <div id="both" role="button" onclick="this.title = 'x'"><template shadowrootmode="closed"><a href="/leak" download style="display: block">8</a></template></div>
    <div id="made" role="button"><template shadowrootmode="closed"><a href="data:text/plain,x" download="x.txt" style="display: block">10</a></template></div>
    <div id="shut-form" role="button"></div> <button id="twice" onclick="fetch('/asked'); fetch('/again')">11</button>
    <script>document.getElementById('shut-form').attachShadow({ mode: 'closed' }).innerHTML = '<form action="mailto:e@example.org"><button style="display: block; width: 100%">12</button></form>'
    for (const id of ['shut', 'kept']) document.getElementById(id).attachShadow({ mode: 'closed' }).innerHTML = '<a href="/export" download style="display: block">9</a>'
    const by = (id, code) => (document.getElementById(id).onclick = code)
    by('lost-svg', () => { const a = document.createElementNS('http://www.w3.org/2000/svg', 'a'); a.setAttribute('href', 'mailto:d@example.org'); a.dispatchEvent(new MouseEvent('click')) })
    by('lost-none', (event) => { const a = document.createElement('a'); a.onclick = () => (event.target.title += 'x'); a.click(); a.dispatchEvent(new MouseEvent('click')) })</script>`);
  const save = (id, code) => `<button id="${id}">${id}</button><script>document.getElementById('${id}').onclick = () => { ${code} }</script>`;
  const put = (doc, address) => `const a = ${doc}.createElement('a'); a.href = '${address}'; a.download = ''; ${doc}.body.append(a); `;
  const stood = '<a id="hidden" href="/out/stood" download hidden></a> <a id="writes" href="mailto:a@example.org" hidden></a>';
  // Each part of this shows a button when it has worked. A request of its own is no reaction.
  const early = `<iframe sandbox="allow-scripts" srcdoc="<script>print(); parent.postMessage(1, '*')</script>"></iframe>
    ${['heard', 'asked', 'returned', 'described', 'real'].map((id) => `<button id="${id}" hidden>${id}</button>`).join(' ')}
    <script>const add = (id) => (document.getElementById(id).hidden = false)
    onmessage = () => add('heard'); const poll = (later) => { const x = new XMLHttpRequest(); x.open('GET', '/poll', later); x.send(); return x.status }; if (poll(false) === 200) add('asked'); setInterval(poll, 700, true)
    addEventListener('popstate', () => add('returned'), { once: true }); onload = () => setTimeout(() => { history.pushState(0, '', '?p'); history.back() })</script>`.replaceAll('</script>"', '&lt;/script>"');
  const outs = page(`${stood} ${early} <a id="none" href="#none-such" hidden></a> <a id="own" href="data:,x" download="x.txt" hidden></a>
    ${save('nowhere', "none.dispatchEvent(new MouseEvent('click'))")} ${save('data', "own.dispatchEvent(new MouseEvent('click'))")} ${save('stood', "hidden.dispatchEvent(new MouseEvent('click'))")} ${save('event', "hidden.dispatchEvent(new Event('click'))")}
    ${save('rises', "hidden.dispatchEvent(new MouseEvent('click', { bubbles: true }))")}
    ${save('put', `${put('document', location('/out/put'))} a.dispatchEvent(new MouseEvent('click')); a.remove()`)}
    ${save('framed', `const f = document.createElement('iframe'); document.body.append(f); const d = f.contentDocument; ${put('d', location('/out/framed'))} a.dispatchEvent(new MouseEvent('click'))`)}
    ${save('window', `const d = window.open('').document; ${put('d', location('/out/window'))} a.dispatchEvent(new MouseEvent('click'))`)}
    ${save('far', `${put('document', `https://127.0.0.1:${far.address().port}/out`)} a.dispatchEvent(new MouseEvent('click')); a.remove()`)}
    <div id="leaks" role="button"><template shadowrootmode="closed"><a href="/out/closed" download style="display: block">c</a></template></div>
    ${save('worker', `new Worker(URL.createObjectURL(new Blob(["new WebSocket('ws://' + '${request.headers.host}' + '/out/worker')"])))`)}
    ${save('waits', "const x = new XMLHttpRequest(); x.open('get', '/out/waits?a', false); x.send()")}
    ${save('later', "const x = new XMLHttpRequest(); x.open('GET', '/out/no', false); x.open('GET', '/out/later'); x.send()")}
    ${save('borrowed', "EventTarget.prototype.dispatchEvent.call(writes, new MouseEvent('click'))")}
    ${save('mail', "writes.dispatchEvent(new MouseEvent('click'))")} ${save('mail-event', "writes.dispatchEvent(new Event('click'))")}
    ${save('mail-rises', "writes.dispatchEvent(new MouseEvent('click', { bubbles: true }))")} ${save('mail-sinks', "writes.dispatchEvent(new MouseEvent('click', { cancelable: true }))")}
    ${save('mail-no', "writes.onclick = (event) => event.preventDefault(); writes.dispatchEvent(new MouseEvent('click', { cancelable: true }))")}
    <iframe id="old" srcdoc="<a href='mailto:b@example.org'>x</a>"></iframe> ${save('inside', "old.contentDocument.querySelector('a').click()")}`);
  const stays = page(`<p id="state">on</p> <button id="dead">d</button> ${save('says', "socket.send('x')")}
    <script>let socket; const open = () => { socket = new WebSocket('ws://' + location.host + '/kept'); socket.onclose = () => { state.firstChild.data = 'off'; open() } }; open()
    const code = "let s; const open = () => { s = new WebSocket('ws://" + location.host + "/kept'); s.onclose = () => { postMessage('off'); open() } }; open(); onmessage = () => s.send('x')"
    const worker = new Worker(URL.createObjectURL(new Blob([code]))); worker.onmessage = () => (state.firstChild.data = 'off'); dead.onclick = () => worker.postMessage('x')</script>`);
  const calls = page(`<button id="dead">d</button> <button id="works" onclick="this.title = 'x'">w</button>
    <script>const code = "setInterval(() => new WebSocket('ws://" + location.host + "/kept'), 300)"; new Worker(URL.createObjectURL(new Blob([code])))</script>`);
  const stun = `{ iceServers: [{ urls: ['stun:127.0.0.1:${udp.address().port}'${own ? `, 'stun:${own}:${udp.address().port}'` : ''}] }] }`;
  const ring = `const p = new RTCPeerConnection(${stun}); p.createDataChannel('x'); p.setLocalDescription()`;
  const rings = page(`<button id="dead">d</button> ${save('rings', ring)} ${save('moves', `new WebTransport('https://127.0.0.1:${udp.address().port}/')`)}
    ${early} <script>{ const p = new RTCPeerConnection(); p.createDataChannel('x'); p.setLocalDescription().then(() => p.localDescription && add('described'))
    if (new WebTransport('https://127.0.0.1:${udp.address().port}/').ready) add('real') }</script>
    ${save('pool', `new RTCPeerConnection({ ...${stun}, iceCandidatePoolSize: 2 })`)}
    <iframe id="near" srcdoc="<script>const ring = () => { ${ring} }</script>"></iframe> ${save('framed', "near.contentWindow.eval('ring()')")}
    <iframe id="foreign" sandbox="allow-scripts" srcdoc="<script>onmessage = () => { ${ring} }; ${ring.replace('const p', 'const q').replaceAll('p.', 'q.')}</script>"></iframe> ${save('foreigner', "foreign.contentWindow.postMessage(1, '*')")}`);
  const leaks = page(`<a id="hidden" href="/out/own" download hidden></a> ${save('gets', "hidden.dispatchEvent(new MouseEvent('click'))")}`);
  const pages = { '/rings': rings, '/leaks': leaks, '/calls': calls, '/outs': outs, '/stays': stays, '/links': links, '/stops': stops, '/sockets': sockets, '/once': once, '/draws': small('/slow'), '/hangs': small('/never') };
  const body =
    pages[request.url] ??
    page(`<button id="fetch" onclick="fetch('/asked', { method: 'POST' })">f</button> <button id="beacon" onclick="navigator.sendBeacon('/beacon')">b</button>
      <a id="leaves" href="/left">l</a> <a id="saves" href="/file" download>s</a> <a id="new" href="/new" target="_blank">n</a>
      <button id="socket">w</button> <button id="dead">d</button>
      <script>const socket = new WebSocket('ws://' + location.host + '/socket'); socket.onopen = () => socket.send(new Blob(['x'])); document.getElementById('socket').onclick = () => socket.send('x')
      navigator.serviceWorker.register('/worker')
      setInterval(() => fetch('/poll?' + Math.random()), 700)</script>`);
  setTimeout(() => response.end(body), { '/slow': 1200, '/leak': 100 }[request.url] ?? 0);
};
const upgrade = (hits) => (request, socket) => {
  hits.push(request.url);
  const accept = createHash('sha1').update(`${request.headers['sec-websocket-key']}258EAFA5-E914-47DA-95CA-C5AB0DC85B11`).digest('base64');
  socket.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${accept}\r\n\r\n`);
  // The first four bits are the kind of the frame. The page sends data (2) when it opens, and a text (1) after a press.
  socket.on('data', (data) => hits.push(['', '/pressed', '/opened'][data[0] & 15] ?? ''));
  socket.on('error', () => {});
  // The browser answers a ping by itself.
  if (request.url === '/kept') {
    const ping = setInterval(() => socket.write(Buffer.from([0x89, 0])), 200);
    socket.on('close', () => clearInterval(ping));
  }
};

// Separate ports keep even identical paths and late WebSocket frames with the case that sent them.
function fixtureServer(hits) {
  return createServer(serve(hits)).on('upgrade', upgrade(hits));
}
const server = fixtureServer([]);
const recorded = (work) => async (say) => {
  const hits = [];
  const local = fixtureServer(hits);
  await new Promise((ready) => local.listen(0, '127.0.0.1', ready));
  try {
    await work(say, `http://127.0.0.1:${local.address().port}`, hits);
  } finally {
    local.closeAllConnections();
    local.close();
  }
};

let failed = 0;
let done = 0;
async function check(name, work) {
  let output = '';
  try {
    output = await work((text) => (output = text));
    console.log(`ok  ${name}`);
  } catch (error) {
    failed++;
    console.log(`FAIL ${name}\n${output}\n${error.message}`);
  }
  done++;
}
const expect = async (say, folder, args, expected, code, more, from) => {
  const result = await run(folder, args, from);
  say(result.output);
  same(results(result.output), expected);
  assert.equal(result.code, code);
  more?.(result.output);
};

try {
  await new Promise((ready) => udp.bind(0, ready));
  second.on('request', serve(secondHits));
  if (own) await new Promise((ready) => second.listen(0, own, ready));
  for (const one of [server, far]) await new Promise((ready) => one.listen(0, '127.0.0.1', ready));
  const origin = `http://127.0.0.1:${server.address().port}`;
  const work = [
    ['the fixture', (say) => expect(say, fixture, ['guide.html'], guide, 1, (output) => {
      assert(output.startsWith(`${engine} `));
      assert.match(output, /^guide\.html$/m);
      assert.doesNotMatch(output, /WebKit does not hold/); // a file is no local address
      assert.match(output, /^A reaction is no proof of the right reaction\./m);
      assert.match(output, /^Ways to a server that were looked at: .* Any other way out was not looked at\.$/m);
      assert.match(output, /^By control and input: 2 nothing changed, 2 refuses, 0 not tried, 2 no verdict, 2 illustration only, 4 reacted$/m);
    })],
    ["the project's own list", async (say) => {
      const folder = join(scratch, 'list');
      mkdirSync(folder);
      writeFileSync(join(folder, 'a.html'), page('<button id="open" onclick="box.hidden = false">o</button><div id="box" hidden><p id="listed">l</p></div>'));
      writeFileSync(join(folder, 'b.html'), page('<button id="second">s</button>'));
      const at = (selector, over) => ({ selector, ...over });
      const more = (name, over) => ({ name, guide: at('button', over), product: at('button') });
      writeFileSync(join(folder, 'list.json'), JSON.stringify({
        guide: { at: 'a.html', do: [{ click: '#open' }], shows: '#box' },
        product: 'a.html',
        controls: [{ name: 'Listed', guide: at('#listed'), product: at('#listed') }, { name: 'Lost', guide: at('#lost'), product: at('#lost') },
          more('Same page, no steps', { do: [], shows: '' }), more('Same steps, other proof', { shows: '#listed' }), more('Other page', { at: 'b.html', do: [], shows: '' })],
      }));
      await expect(say, scratch, ['list/list.json', '--timeout', '3000'], { open: DEAD, listed: [DEAD, UNFOCUSED], second: DEAD, page: 'not tried: "#lost" finds 0 elements=' }, 1, (output) => {
        assert.deepEqual(output.match(/[ab]\.html$/gm), ['a.html', 'a.html', 'a.html', 'b.html']);
        assert.match(output, /^  not tried         a control of the list, every input: "#lost"/m);
        assert.match(output, /^file:\/\/\/.*b\.html$/m);
      });
    }],
    ['a page that answers slowly', (say) => expect(say, scratch, [`${origin}/slow`, '--timeout', '1000', '--mark', 'body'], Object.fromEntries('fetch beacon leaves saves new socket'.split(' ').map((id) => [id, 'reacted: ']).concat([['dead', 'illustration only: ']])), 0)],
    ['a page that draws when its data arrives', (say) => expect(say, scratch, [`${origin}/draws`], { b: ['reacted: the page changed at <p id="out">=', 'reacted: Enter: the page changed at <p id="out">='] }, 0, (output) => assert.doesNotMatch(output, /without a press/))],
    ['a control that is gone the second time', recorded((say, origin) => expect(say, scratch, [`${origin}/once`], { b: 'not tried: it was not there when the page was opened again=' }, 1))],
    ['a page with a request that never ends', (say) => expect(say, scratch, [`${origin}/hangs`], { b: ['reacted: the page changed at <p id="out">=', 'reacted: Enter: the page changed at <p id="out">='] }, 0)],
    ['an address without a clipboard', (say) => expect(say, scratch, ['data:text/html,<button id="b" onclick="print()">b</button>'], { b: ['reacted: prints (blocked)=', 'reacted: Enter: prints (blocked)='] }, 0)],
    ['a page that is not there', (say) => expect(say, scratch, ['none.html'], { page: 'not tried: HTTP 404=' }, 1)],
    ['an address that answers 404', (say) => expect(say, scratch, [`${origin}/gone`], { page: 'not tried: HTTP 404=' }, 1, (output) => assert.match(output, /^http.*\/gone\n  not tried         the page, every input: HTTP 404$/m))],
    ['nothing reaches the server', recorded(async (say, origin, hits) => {
      const asks = (what) => [`reacted: asks for ${what} (blocked)=`, `reacted: Enter: asks for ${what} (blocked)=`];
      await expect(say, scratch, [`${origin}/page`], {
        fetch: asks(`POST ${origin}/asked`),
        beacon: asks(`POST ${origin}/beacon`),
        leaves: asks(`GET ${origin}/left`),
        saves: [`reacted: downloads ${origin}/file (blocked)=`, `reacted: Enter: downloads ${origin}/file (blocked)=`],
        new: asks(`GET ${origin}/new`),
        socket: ['reacted: sends a message (blocked)=', 'reacted: Enter: sends a message (blocked)='],
        dead: DEAD,
      }, 1, (output) => assert.match(output, /1 things that change without a press, such as GET http.*\/poll$/m));
      assert.deepEqual([...new Set(hits.map((url) => url.split('?')[0]))].filter((url) => !['/favicon.ico', ''].includes(url)).sort(), ['/opened', '/page', '/poll', '/socket']);
    })],
    ['a handler that stops the event', recorded(async (say, origin, hits) => {
      const both = (what) => [`reacted: ${what} (blocked)=`, `reacted: Enter: ${what} (blocked)=`];
      const saved = both(`downloads ${origin}/export`);
      await expect(say, scratch, [`${origin}/stops`], {
        saves: saved, now: saved, old: saved, open: saved, made: saved,
        mail: both('leads to mailto:a@example.org'),
        sends: both('leads to mailto:b@example.org'),
        keeps: DEAD, first: DEAD, stays: DEAD, returns: DEAD, passes: DEAD, inside: DEAD, within: DEAD,
        row: ['reacted: the page changed at ', UNFOCUSED],
        told: CHANGED, own: CHANGED, other: CHANGED, goes: CHANGED, reads: CHANGED,
      }, 1);
      assert(!hits.includes('/export'));
    })],
    ['every kind of link', recorded(async (say, origin, hits) => {
      const both = (what) => [`reacted: ${what}=`, `reacted: Enter: ${what}=`];
      const saved = both(`downloads ${origin}/export (blocked)`);
      const mailed = (who) => both(`leads to mailto:${who}@example.org (blocked)`);
      // No script sees into a closed shadow root in the markup. The network stops the request, but not in WebKit on a local address.
      const leak = engine !== 'webkit' ? `asks for GET ${origin}/leak (blocked)` : `downloads ${origin}/leak (NOT blocked, the server was asked)`;
      await expect(say, scratch, [`${origin}/links`], {
        svg: saved, 'svg-stop': saved, area: saved, 'area-stop': saved, 'lost-area': saved,
        'svg-mail': mailed('a'), 'svg-mail-stop': mailed('b'), xlink: mailed('c'), 'lost-svg': mailed('d'),
        'lost-none': CHANGED, bad: both('leads to http://[ (blocked)'), shut: [saved[0], UNFOCUSED], kept: [DEAD, UNFOCUSED], leaks: [`reacted: ${leak}=`, UNFOCUSED],
        made: ['reacted: leads to data:text/plain,x (blocked)=', UNFOCUSED], 'shut-form': [mailed('e')[0], UNFOCUSED],
        twice: both(`asks for GET ${origin}/asked (blocked)`),
        both: [engine !== 'webkit' ? 'reacted: ' : `reacted: the page changed at <div id="both" role="button" onclick="this.title = 'x'" title="x">; ${leak}=`, UNFOCUSED],
      }, 1, (output) => assert.match(output, /button "5" <button id="lost-none">/));
      assert(!hits.includes('/export'));
      assert.equal(hits.includes('/leak'), engine === 'webkit');
    })],
    ['downloads and mail that a script starts', recorded(async (say, origin, hits) => {
      const local = engine === 'webkit';
      const both = (what) => [`reacted: ${what}`, `reacted: Enter: ${what}`];
      const out = (path) => both(local ? `downloads ${origin}/out/${path} (NOT blocked, the server was asked)=` : `asks for GET ${origin}/out/${path} (blocked)=`);
      const asked = `https://127.0.0.1:${far.address().port}/out`;
      const mail = both(`leads to mailto:a@example.org${engine === 'chromium' ? ' (blocked)' : ''}=`); // Chromium lets the page stop it
      await expect(say, scratch, [`${origin}/outs`], {
        stood: out('stood'), rises: out('stood'), put: out('put'), leaks: [out('closed')[0], UNFOCUSED],
        event: local ? out('stood') : DEAD, 'mail-event': local ? mail : DEAD, // only WebKit follows a link then
        heard: DEAD, asked: DEAD, returned: DEAD, nowhere: DEAD, data: both('leads to data:,x (blocked)='),
        framed: both(''), window: both(local ? `opens a window; downloads ${origin}/out/window (NOT blocked, the server was asked)=` : 'opens a window='), far: both(local ? '' : `asks for GET ${asked} (blocked)=`),
        waits: both(`asks for GET ${origin}/out/waits (blocked)=`), later: both(`asks for GET ${origin}/out/later (blocked)=`), borrowed: mail,
        worker: both('asks for '), mail, 'mail-rises': mail, 'mail-sinks': mail, 'mail-no': DEAD, inside: both('leads to mailto:b@example.org (blocked)='),
      }, 1, (output) => {
        assert.equal(/^webkit .*\nWebKit does not hold back everything on a local address/.test(output), local);
        assert.doesNotMatch(output, local ? /data:.*NOT blocked/ : /NOT blocked/);
      });
      const got = [...new Set([...farHits, ...hits.filter((url) => url.startsWith('/out/'))])].sort();
      if (local) assert.deepEqual(got.filter((url) => /waits|later|no/.test(url)), []), assert(got.includes('/out/stood'));
      else assert.deepEqual(got, []);
    })],
    ['an open connection stays open', recorded(async (say, origin, hits) => {
      const before = hits.filter((url) => url === '/pressed').length;
      const said = 'sends a message (blocked)=';
      await expect(say, scratch, [`${origin}/stays`], { dead: DEAD, says: [`reacted: ${said}`, `reacted: Enter: ${said}`] }, 1);
      // On a local address WebKit does not hold back what a worker sends.
      assert.equal(hits.filter((url) => url === '/pressed').length > before, engine === 'webkit');
    })],
    ['calls over WebRTC and WebTransport', async (say) => {
      // Without the command they do send.
      const plain = await launch(project, engine);
      const open = await plain.newPage();
      for (const id of ['rings', 'moves']) {
        await open.goto(`${origin}/rings`);
        const before = datagrams;
        await open.click(`#${id}`);
        for (let left = 50; left && datagrams === before; left--) await new Promise((done) => setTimeout(done, 100));
        assert(datagrams > before, `${id} sends nothing without the command either`);
      }
      await plain.close();
      await new Promise((done) => setTimeout(done, 500));
      const before = datagrams;
      const both = (what) => [`reacted: ${what} (blocked)=`, `reacted: Enter: ${what} (blocked)=`];
      const call = both('opens a WebRTC connection');
      await expect(say, scratch, [`${origin}/rings`], {
        rings: call, framed: call, foreigner: call, moves: both(`opens a WebTransport connection to https://127.0.0.1:${udp.address().port}/`), pool: DEAD, dead: DEAD,
        heard: DEAD, asked: DEAD, returned: DEAD,
        ...(engine === 'webkit' ? {} : { described: DEAD, real: DEAD }), // there the page has the real ones
      }, 1);
      assert.equal(datagrams, before);
    }],
    ['where WebKit goes past the proxy', recorded(async (say, origin, hits) => {
      const local = engine === 'webkit';
      const top = (output) => /^webkit .*\nWebKit does not hold back everything on a local address/.test(output);
      const got = async (address, out, requests) => {
        const there = requests.filter((url) => url.startsWith('/out/own')).length;
        const what = out ? 'downloads ' : 'asks for ';
        await expect(say, scratch, [address], { gets: [`reacted: ${what}`, `reacted: Enter: ${what}`] }, 0, (output) => {
          assert.equal(top(output), out);
          assert.equal(output.includes('NOT blocked'), out);
        });
        assert.equal(requests.filter((url) => url.startsWith('/out/own')).length > there, out);
      };
      if (own) await got(`http://${own}:${second.address().port}/leaks`, local, secondHits);
      // A name of this machine goes through the proxy.
      await got(`${origin.replace('127.0.0.1', 'app.localhost')}/leaks`, false, hits);
      // A link in a file that leads to this machine is held as well.
      // Another case runs at the same time, so only the address that this page asks for counts.
      const asked = () => hits.filter((url) => url.startsWith('/out/own')).length;
      const before = asked();
      writeFileSync(join(scratch, 'leaks.html'), page(`<a id="hidden" href="${origin}/out/own" download hidden></a> <button id="gets" onclick="window.hidden.dispatchEvent(new MouseEvent('click'))">g</button>`));
      await expect(say, scratch, ['leaks.html'], { gets: ['reacted: asks for ', 'reacted: Enter: asks for '] }, 0, (output) => assert(!top(output)));
      assert.equal(asked(), before);
    })],
    ['a worker that connects by itself', (say) => expect(say, scratch, [`${origin}/calls`], {
      dead: engine === 'webkit' ? DEAD : `nothing changed: or a request to ${origin.slice(7)}, which cannot be told from those that the page makes by itself=`,
      works: CHANGED,
    }, 1, (output) => assert.equal(output.includes('\nWebKit does not hold back everything'), engine === 'webkit'))],
    ['a press that opens a connection', recorded(async (say, origin, hits) => {
      const asks = `asks for a connection to ${origin.replace('http', 'ws')}/connect (blocked)=`;
      await expect(say, scratch, [`${origin}/sockets`], { opens: [`reacted: ${asks}`, `reacted: Enter: ${asks}`], dead: DEAD }, 1);
      assert(hits.includes('/again'));
      assert(!hits.some((url) => url.startsWith('/connect')));
    })],
    ...cases.map(([name, html, expected, code, args = [], more], i) => [name, (say) => {
      const folder = join(scratch, `case-${i}`);
      mkdirSync(folder);
      writeFileSync(join(folder, 'page.html'), html);
      return expect(say, folder, ['page.html', ...args], expected, code, more);
    }]),
    ...removals.map(([name, file, rule, without, changed], i) => [`without the rule for "${name}"`, async (say) => {
      const from = join(scratch, `without-${i}`);
      cpSync(scripts, from, { recursive: true });
      const text = readFileSync(join(from, file), 'utf8');
      assert(text.includes(rule), `no "${rule}" in ${file}`);
      writeFileSync(join(from, file), text.replace(rule, () => without));
      const { output } = await run(fixture, ['guide.html'], from);
      say(output);
      const found = results(output);
      const differs = Object.keys(guide).filter((id) => {
        try {
          same({ [id]: found[id] }, { [id]: guide[id] });
        } catch {
          return true;
        }
      });
      assert.deepEqual(differs.sort(), changed);
    }]),
  ];
  // Two at once. Each run opens four browsers.
  const waiting = work.filter(([name]) => name.includes(only));
  const worker = async () => {
    for (let next; (next = waiting.shift()); ) await check(...next);
  };
  await Promise.all([worker(), worker()]);
  console.log(`${done - failed} of ${done} cases passed in ${engine}`);
  process.exitCode = failed || !done ? 1 : 0;
} finally {
  server.closeAllConnections();
  server.close();
  far.close();
  udp.close();
  second.closeAllConnections();
  second.close();
  rmSync(scratch, { recursive: true, force: true });
}
