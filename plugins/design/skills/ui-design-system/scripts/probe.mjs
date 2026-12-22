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

async function exercise(browser, width, forcedColors) {
  const page = await browser.newPage({
    viewport: { width, height: 450 },
    forcedColors,
    reducedMotion: 'reduce',
  });
  try {
    await page.goto(new URL('../assets/conformance/probe.html', import.meta.url).href);
    const forced = await page.evaluate(() => matchMedia('(forced-colors: active)').matches);
    assert.equal(forced, forcedColors === 'active', 'Forced-colour emulation unavailable');
    const guide = page.getByRole('region', { name: 'Guide' }).getByRole('heading');
    const product = page.getByRole('region', { name: 'Product' }).getByRole('heading');
    await compareType(guide, product);
    await product.evaluate((el) => (el.style.letterSpacing = '-1px'));
    await assert.rejects(compareType(guide, product), /Typography drift/);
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
    await assert.rejects(binding(control, { ...spec, token: '--other-height' }), /does not drive/);
    await assert.rejects(binding(control, { ...spec, fallback: '26px' }), /Unexpected fallback/);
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
      await assert.rejects(distinctAtRest(control, action), /Indistinguishable/);
    }
    console.log(
      JSON.stringify({
        browser: browser.version(),
        width,
        forcedColors,
        geometry,
        negativeControls: forced ? 4 : 3,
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
