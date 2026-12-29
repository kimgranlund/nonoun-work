// What drift.mjs and press.mjs share: the project's Playwright, one element, the steps of a list, a time limit.
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { Refused } from './drift-core.mjs';

const refuse = (why) => {
  throw new Refused(why);
};

export async function one(page, selector) {
  const found = page.locator(selector);
  await found.waitFor().catch(() => {});
  const count = await found.count();
  if (count !== 1) throw Error(`"${selector}" finds ${count} elements`);
  if (!(await found.isVisible())) throw Error(`"${selector}" is not visible`);
  return found;
}
export async function steps(page, { do: list = [], shows }) {
  for (const step of list) {
    if (step.click) await (await one(page, step.click)).click();
    else if (step.hover) await (await one(page, step.hover)).hover();
    else if (step.fill) await (await one(page, step.fill)).fill(step.text);
    else if (step.press) await page.keyboard.press(step.press);
    else throw Error(`no step ${JSON.stringify(step)}: click, hover, fill or press`);
  }
  if (shows) await one(page, shows);
}

// A page that is stuck in a script answers nothing, and the calls that read it have no limit of their own.
export function within(ms, work) {
  const late = new Promise((_, no) => {
    AbortSignal.timeout(ms).onabort = () => no(Error(`the page gave no answer in ${ms} ms`));
  });
  return Promise.race([work, late]);
}

export async function launch(folder, engine, options) {
  const load = createRequire(join(resolve(folder), 'package.json'));
  for (const id of ['playwright', 'playwright-core', '@playwright/test']) {
    let playwright;
    try {
      playwright = load(id);
    } catch {
      continue;
    }
    return playwright[engine].launch(options).catch((error) => refuse(`${engine} does not start: ${error.message.split('\n')[0]}`));
  }
  refuse(`no Playwright in ${resolve(folder)}: run this in the project that has it, or name its folder with --playwright`);
}
