import './node-version.mjs';
// Run only in a disposable page with a trusted Playwright install.
import assert from 'node:assert/strict';
import { existsSync, realpathSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

export async function measure(locator, properties) {
  return locator.evaluate((el, keys) => {
    const style = getComputedStyle(el);
    const { width, height } = el.getBoundingClientRect();
    return { width, height, styles: Object.fromEntries(keys.map((k) => [k, style.getPropertyValue(k)])) };
  }, properties);
}

// Resolve the token at its actual owner, including inherited aliases and CSS fallback.
export async function binding(locator, { owner, token, property, expected, sentinel, changed, fallback }) {
  assert(token.startsWith('--') && changed !== expected, 'Choose a distinct sentinel');
  const observed = await locator.evaluate(
    (el, { owner, token, property, sentinel }) => {
      const source = el.closest(owner);
      if (!source) throw Error('Missing token owner');
      const read = () => getComputedStyle(el).getPropertyValue(property);
      const saved = source.getAttribute('style');
      const baseline = read();
      try {
        source.style.setProperty(token, sentinel, 'important');
        const perturbed = read();
        source.style.setProperty(token, 'initial', 'important');
        return { baseline, perturbed, fallback: read() };
      } finally {
        if (saved === null) source.removeAttribute('style');
        else source.setAttribute('style', saved);
      }
    },
    { owner, token, property, sentinel },
  );
  assert.equal(observed.baseline, expected, 'Unexpected baseline ' + property);
  assert.equal(observed.perturbed, changed, 'Token does not drive ' + property);
  if (fallback !== undefined) assert.equal(observed.fallback, fallback, 'Unexpected fallback ' + property);
  return observed;
}

// Compare the same stable region in two states with focus and hover removed.
export async function distinctAtRest(
  locator,
  { attribute, before, after, activate, park, region = locator },
) {
  const sample = async (expected) => {
    await park();
    assert.equal(await locator.getAttribute(attribute), expected, 'Incorrect semantic state');
    assert(
      !(await locator.evaluate((el) => el.matches(':hover,:focus,:focus-within'))),
      'Control still active',
    );
    return region.screenshot({ animations: 'disabled', caret: 'hide' });
  };
  assert.notEqual(before, after);
  const initial = await sample(before);
  await activate();
  const final = await sample(after);
  assert(!initial.equals(final), 'Indistinguishable at rest');
  return { initial, final };
}

export async function compareType(reference, actual) {
  const properties = ['font-family', 'font-size', 'font-weight', 'letter-spacing', 'line-height'];
  const sample = async (locator) => {
    await locator.evaluate((el) => el.ownerDocument.fonts.ready.then(() => true));
    return (await measure(locator, properties)).styles;
  };
  const expected = await sample(reference);
  assert.deepEqual(await sample(actual), expected, 'Typography drift');
  return expected;
}

// Matched controls. Each side is { host, component, part, fixture, variant, state, role, name, page, context, control,
// partSelector, proof }. Selectors locate, and the page has to prove what they found: `context` is { selector, role,
// name }, `control` is looked up inside it, `partSelector` inside the control. Every part needs one, except the part
// named `control`, which is the control itself. `proof` maps component, variant and state to a selector the control matches, and fixture to one that the
// control or an ancestor matches. Playwright 1.49 or later.
const PROVEN = ['component', 'fixture', 'variant', 'state'];
const SHARED = ['component', 'part', 'fixture', 'variant', 'state', 'role', 'name'];
const quoted = ({ role, name }) => `${role} "${name}"`;

async function observe(side) {
  const { page, context, proof = {} } = side;
  const region = page.locator(context.selector);
  const facts = {
    contexts: await region.count(),
    contextNamed: await region.and(page.getByRole(context.role, { name: context.name, exact: true })).count(),
    environment: await page.evaluate(() => ({
      width: innerWidth,
      height: innerHeight,
      scale: devicePixelRatio,
      dark: matchMedia('(prefers-color-scheme: dark)').matches,
      forcedColors: matchMedia('(forced-colors: active)').matches,
      reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches,
    })),
  };
  const control = region.locator(side.control);
  facts.controls = await control.count();
  if (facts.contexts !== 1 || facts.controls !== 1) return { facts };
  facts.named = await control.and(page.getByRole(side.role, { name: side.name, exact: true })).count();
  facts.shown = (await control.ariaSnapshot()).split('\n')[0].replace(/^- /, '');
  facts.proven = await control.evaluate(
    (el, rules) =>
      Object.fromEntries(
        rules.map(([field, selector]) => [
          field,
          Boolean(selector) && (field === 'fixture' ? el.closest(selector) !== null : el.matches(selector)),
        ]),
      ),
    PROVEN.map((field) => [field, proof[field]]),
  );
  const part = side.partSelector ? control.locator(side.partSelector) : control;
  facts.parts = await part.count();
  return { facts, part };
}

// Pure: what the page failed to show for one side.
export function unproven(side, facts) {
  const where = `${side.host}: `;
  const { context } = side;
  if (facts.contexts !== 1) return [where + `${facts.contexts} contexts match ${context.selector}`];
  if (facts.contextNamed !== 1) return [where + `the context is not ${quoted(context)}`];
  if (facts.controls !== 1)
    return [where + `${facts.controls} controls match ${side.control} in ${quoted(context)}`];
  const problems = [];
  if (facts.named !== 1) problems.push(where + `expected ${quoted(side)}, the page shows ${facts.shown}`);
  for (const field of PROVEN)
    if (!facts.proven[field]) problems.push(where + `the page does not prove ${field} ${side[field]}`);
  if (facts.parts !== 1) problems.push(where + `${facts.parts} parts match ${side.part}`);
  return problems;
}

const WHOLE = 'control'; // the part name for the control itself

// Pure: whether two descriptions name one control in one situation.
export function mismatched(guide, product) {
  const problems = [];
  for (const side of [guide, product])
    for (const field of ['host', ...SHARED])
      if (typeof side[field] !== 'string' || !side[field].trim())
        problems.push(`${side.host || 'a side'}: ${field} is missing`);
  // A part that nobody located must never be named in a result.
  for (const side of [guide, product])
    if ((side.part === WHOLE) === Boolean(side.partSelector))
      problems.push(
        side.part === WHOLE
          ? `${side.host}: part ${WHOLE} is the control itself and takes no partSelector`
          : `${side.host}: part ${side.part} has no partSelector`,
      );
  if (guide.host === product.host) problems.push(`both sides are ${guide.host}`);
  for (const field of SHARED)
    if (guide[field] !== product[field])
      problems.push(`${field}: ${guide.host} ${guide[field]}, ${product.host} ${product[field]}`);
  return problems;
}

// Engines lay out in steps of 1/60 or 1/64 px, so two equal boxes can differ by one step. Styles compare exactly.
const LAYOUT_STEP = 0.02;

// Pure: every measured value that differs, by name.
export function differences(guide, product) {
  const flat = ({ width, height, styles }) => ({ width, height, ...styles });
  const [a, b] = [flat(guide), flat(product)];
  return Object.keys(a)
    .filter((key) =>
      typeof a[key] === 'number' ? Math.abs(a[key] - b[key]) > LAYOUT_STEP : a[key] !== b[key],
    )
    .map((key) => ({ property: key, guide: a[key], product: b[key] }));
}

const describe = (side) =>
  `  ${side.host}: ${side.component} ${side.part}, ${quoted(side)} in ${quoted(side.context)}, ` +
  `fixture ${side.fixture}, variant ${side.variant}, state ${side.state}`;

// Fails, naming both sides, unless the page shows the same control and part on each. Reads no geometry.
export async function sameControl(guide, product) {
  const refuse = (problems) =>
    assert(
      !problems.length,
      ['Not the same control', ...problems.map((p) => '  ' + p), describe(guide), describe(product)].join('\n'),
    );
  refuse(mismatched(guide, product));
  const seen = [await observe(guide), await observe(product)];
  const problems = [...unproven(guide, seen[0].facts), ...unproven(product, seen[1].facts)];
  const environments = seen.map(({ facts }) => JSON.stringify(facts.environment));
  if (environments[0] !== environments[1])
    problems.push(`environment: ${guide.host} ${environments[0]}, ${product.host} ${environments[1]}`);
  refuse(problems);
  return { guide: seen[0].part, product: seen[1].part };
}

async function known(locator, properties) {
  const sample = await measure(locator, properties);
  for (const [key, value] of Object.entries(sample.styles)) assert(value !== '', 'No computed value for ' + key);
  return sample;
}

// Matched comparison: identity first, then the size and the listed properties of one part. A side that cannot run is
// { host, unavailable: why }: the result is then unverified, never a pass.
export async function matched(guide, product, properties) {
  assert(properties.length, 'List the properties to compare');
  const absent = [guide, product].find((side) => side.unavailable);
  if (absent)
    return {
      check: 'matched comparison',
      result: 'unverified',
      shows: `nothing was compared: ${absent.host} could not run (${absent.unavailable})`,
    };
  const parts = await sameControl(guide, product);
  const expected = await known(parts.guide, properties);
  const found = differences(expected, await known(parts.product, properties));
  assert(
    !found.length,
    `Matched comparison: ${guide.component} ${guide.part} differs\n` +
      found.map((d) => `  ${d.property}: ${guide.host} ${d.guide}, ${product.host} ${d.product}`).join('\n'),
  );
  return {
    check: 'matched comparison',
    result: 'pass',
    shows: `${quoted(guide)}, part ${guide.part}, has the same size and ${properties.join(', ')} in ${guide.host} and ${product.host}`,
  };
}

// Shared scale check: one property on any two controls. It says nothing about which controls they are.
export async function sharedScale(first, second, property) {
  const values = [];
  for (const locator of [first, second]) values.push((await known(locator, [property])).styles[property]);
  assert.equal(values[1], values[0], 'Shared scale: ' + property + ' differs');
  return {
    check: 'shared scale',
    result: 'pass',
    shows: `two controls have ${property} ${values[0]}; whether they are the same control was not checked`,
  };
}

// The fixture's one action on each side, in the native markup of each.
function actionSides(page) {
  const shared = {
    page,
    component: 'action',
    part: 'label',
    fixture: 'note-7',
    variant: 'quiet',
    state: 'rest',
    role: 'button',
    name: 'Save draft',
  };
  const proof = { fixture: '[data-record="note-7"]', state: ':enabled:not(:hover, :focus-within, :active)' };
  return {
    guide: {
      ...shared,
      host: 'guide',
      context: { selector: '#guide', role: 'region', name: 'Guide' },
      control: '[data-slot=primary]',
      partSelector: '.label',
      proof: { ...proof, component: '.action', variant: '[data-variant=quiet]' },
    },
    product: {
      ...shared,
      host: 'product',
      context: { selector: '#product', role: 'region', name: 'Product' },
      control: 'footer > :first-child',
      partSelector: '.app-label',
      proof: { ...proof, component: '.app-action', variant: '.app-quiet' },
    },
  };
}

async function exerciseMatched(browser, page, options, refuses) {
  const { guide, product } = actionSides(page);
  const properties = ['padding-inline-start', 'padding-inline-end', 'font-size', 'line-height'];
  const compare = (other = product) => matched(guide, other, properties);
  const [inGuide, inProduct] = [guide, product].map((s) => page.locator(s.context.selector).locator(s.control));
  const label = inProduct.locator(product.partSelector);
  // Change the product for one refusal, then put it back.
  const broken = async (locator, change, diagnostic) => {
    const saved = await locator.evaluate((el) => el.outerHTML);
    const handle = await locator.elementHandle();
    await handle.evaluate(change);
    try {
      await refuses(compare(), diagnostic);
    } finally {
      await handle.evaluate((el, html) => (el.outerHTML = html), saved);
    }
  };
  const results = [await compare()];

  // Another action with the same height, size and styles: only identity tells them apart.
  const before = await measure(label, properties);
  await label.evaluate((el) => (el.textContent = 'Delete draft'));
  assert.deepEqual(await measure(label, properties), before, 'The other action must measure the same');
  results.push(await sharedScale(inGuide, inProduct, 'height'));
  const other = /Not the same control\n  product: expected button "Save draft", the page shows button "Delete draft"\n  guide: action label.*\n  product: action label/;
  await refuses(compare(), other);
  // Identity comes first: a geometry difference as well does not change the diagnosis.
  await label.evaluate((el) => (el.style.paddingInline = '12px'));
  await refuses(compare(), other);
  await label.evaluate((el) => {
    el.textContent = 'Save draft';
    el.removeAttribute('style');
  });
  await compare();

  // The part's padding alone, inside an unchanged outer height.
  const { height } = await measure(inProduct, []);
  await label.evaluate((el) => (el.style.paddingInlineStart = '12px'));
  assert.equal((await measure(inProduct, [])).height, height);
  await sharedScale(inGuide, inProduct, 'height');
  await refuses(compare(), /action label differs\n  padding-inline-start: guide 8px, product 12px$/);
  // An equal literal matches, and only the token trace shows that the product left the scale.
  const trace = {
    owner: 'html',
    token: '--action-indent',
    property: 'padding-inline-start',
    expected: '8px',
    sentinel: '19px',
    changed: '19px',
  };
  await label.evaluate((el) => (el.style.paddingInlineStart = '8px'));
  await compare();
  await refuses(binding(label, trace), /does not drive/);
  await label.evaluate((el) => el.removeAttribute('style'));
  await compare();
  await binding(inGuide.locator(guide.partSelector), trace);
  await binding(label, trace);

  // Each fact the page has to prove.
  await broken(page.locator('#product'), (el) => el.setAttribute('aria-label', 'Archive'), /context is not region/);
  await broken(inProduct, (el) => el.setAttribute('role', 'link'), /page shows link "Save draft"/);
  await broken(inProduct, (el) => el.classList.remove('app-action'), /not prove component action/);
  await broken(inProduct, (el) => el.classList.remove('app-quiet'), /not prove variant quiet/);
  await broken(page.locator('#product footer'), (el) => (el.dataset.record = 'note-8'), /not prove fixture note-7/);
  await broken(inProduct, (el) => el.focus(), /not prove state rest/);
  await broken(label, (el) => el.classList.remove('app-label'), /0 parts match label/);
  // A named part that neither side locates: the control would be measured in its place, and the padding missed.
  const unlocated = { partSelector: undefined };
  await refuses(
    matched({ ...guide, ...unlocated }, { ...product, ...unlocated }, properties),
    /guide: part label has no partSelector\n  product: part label has no partSelector/,
  );
  const whole = { part: 'control', partSelector: undefined };
  assert.match((await matched({ ...guide, ...whole }, { ...product, ...whole }, ['height'])).shows, /part control, /);
  await refuses(compare({ ...product, context: { ...product.context, selector: 'section' } }), /2 contexts match/);
  await refuses(compare({ ...product, control: 'footer > *' }), /2 controls match/);
  await refuses(matched(guide, product, ['paddding']), /No computed value for paddding/);
  const wide = await browser.newPage({
    ...options,
    viewport: { ...options.viewport, width: options.viewport.width + 1 },
  });
  try {
    await wide.goto(page.url());
    await refuses(compare({ ...product, page: wide }), /environment: guide/);
  } finally {
    await wide.close();
  }
  await compare();
  return results;
}

async function exercise(browser, width, forcedColors) {
  const options = { viewport: { width, height: 450 }, forcedColors, reducedMotion: 'reduce' };
  const page = await browser.newPage(options);
  let negativeControls = 0;
  const refuses = async (attempt, diagnostic) => {
    await assert.rejects(attempt, diagnostic);
    negativeControls += 1;
  };
  try {
    await page.goto(new URL('../assets/conformance/probe.html', import.meta.url).href);
    const forced = await page.evaluate(() => matchMedia('(forced-colors: active)').matches);
    assert.equal(forced, forcedColors === 'active', 'Forced-color emulation unavailable');
    const guide = page.getByRole('region', { name: 'Guide' }).getByRole('heading');
    const product = page.getByRole('region', { name: 'Product' }).getByRole('heading');
    await compareType(guide, product);
    await product.evaluate((el) => (el.style.letterSpacing = '-1px'));
    await refuses(compareType(guide, product), /Typography drift/);
    await product.evaluate((el) => el.style.removeProperty('letter-spacing'));
    const output = page.locator('output');
    const literal = '<a href="#">Item</a>';
    // The fixture allows three choices and falls back to plain text. Check recovery too.
    for (const count of [2, 3, 4, 2]) {
      const labels = [literal, 'x'.repeat(100), 'third', 'fourth'].slice(0, count);
      await page.evaluate((values) => window.renderChoices(values), labels);
      assert.equal(await output.textContent(), count === 4 ? 'Too many items' : labels.join(' · '));
      assert.equal(await output.locator('*').count(), 0);
      assert(
        await output.evaluate((el) => el.scrollWidth <= el.clientWidth),
        'Unexpected horizontal overflow',
      );
    }
    const control = page.getByRole('switch', { name: 'Monitor' });
    const geometry = await measure(control, ['padding-inline-start', 'border-radius', 'font-size']);
    assert.equal(geometry.height, 32);
    assert.deepEqual(Object.values(geometry.styles), ['10px', '8px', '16px']);
    const spec = {
      owner: 'html',
      token: '--control-height',
      property: 'height',
      expected: '32px',
      sentinel: '41px',
      changed: '41px',
      fallback: '28px',
    };
    const original = await page.locator('html').getAttribute('style');
    await binding(control, spec);
    await refuses(binding(control, { ...spec, token: '--other-height' }), /does not drive/);
    await refuses(binding(control, { ...spec, fallback: '26px' }), /Unexpected fallback/);
    assert.equal((await page.locator('html').getAttribute('style')) || '', original || '');
    const action = {
      attribute: 'aria-checked',
      before: 'false',
      after: 'true',
      activate: () => control.press('Space'),
      park: async () => {
        await page.mouse.move(width - 2, 430);
        await control.blur();
      },
    };
    await distinctAtRest(control, action);
    if (forced) {
      await control.press('Space');
      await control.evaluate((el) => el.classList.add('broken'));
      await refuses(distinctAtRest(control, action), /Indistinguishable/);
    }
    const comparisons = await exerciseMatched(browser, page, options, refuses);
    console.log(
      JSON.stringify({
        browser: browser.version(),
        width,
        forcedColors,
        geometry,
        comparisons,
        negativeControls,
      }),
    );
  } finally {
    await page.close();
  }
}

if (
  process.argv[1] &&
  existsSync(process.argv[1]) &&
  import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href
) {
  const [file, engine = 'chromium', ...extra] = process.argv.slice(2);
  assert(
    file && !extra.length && ['chromium', 'webkit', 'firefox'].includes(engine),
    'Usage: node scripts/probe.mjs TRUSTED_PLAYWRIGHT_ENTRY [chromium|webkit|firefox]',
  );
  const playwright = await import(pathToFileURL(resolve(file)).href);
  const browser = await playwright[engine].launch();
  try {
    for (const width of [320, 1024])
      for (const mode of ['none', 'active']) await exercise(browser, width, mode);
  } finally {
    await browser.close();
  }
}
