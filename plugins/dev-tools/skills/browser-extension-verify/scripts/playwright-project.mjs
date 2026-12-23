// Generated copy of plugins/dev-tools/skills/chrome-extension/scripts/playwright-project.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
import { existsSync } from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'

// Resolve only from a caller-supplied trusted test project. Never install into the skill.
export function loadPlaywright(project) {
  function skip(reason) {
    console.log('skip: ' + reason)
    console.log('outstanding: set up full Chromium as in references/verification.md, then run node ' +
      path.relative(process.cwd(), process.argv[1]) + ' <project-with-playwright>')
    console.log('runtime: unverified (no browser run was recorded)')
    process.exit(0)
  }
  if (!project) skip('no Playwright project given')
  if (!existsSync(project)) skip('missing project ' + project)
  const req = createRequire(path.resolve(project, 'package.json'))
  let name
  for (const candidate of ['playwright', 'playwright-core']) {
    try { name = req.resolve(candidate); break }
    catch (e) { if (e.code !== 'MODULE_NOT_FOUND') throw e }
  }
  if (!name) skip('no playwright in ' + project)
  const pw = req(name)
  const executable = pw.chromium.executablePath()
  if (!existsSync(executable)) skip("Playwright's Chromium is not installed (" + executable + ")")
  return pw
}
