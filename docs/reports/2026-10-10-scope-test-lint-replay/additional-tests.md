# Additional flagged tests

[Replay and method](../2026-10-10-scope-test-lint-replay.md)

## Plan 1

| Flagged test | Matched basename | Known miss |
|---|---|---|
| `.claude/docs/spec/a2a-foundations.spec.md` | produce,session | no |
| `.claude/docs/spec/a2ui-catalog.spec.md` | produce | no |
| `.claude/docs/spec/a2ui-chat.spec.md` | meta-line,produce,session | no |
| `.claude/docs/spec/a2ui-container-vocabulary.spec.md` | produce,session | no |
| `.claude/docs/spec/a2ui-ecosystem-alignment.spec.md` | produce,session | no |
| `.claude/docs/spec/a2ui-expert-harness.spec.md` | produce | no |
| `.claude/docs/spec/a2ui-live-agent.spec.md` | meta-line,produce,session | no |
| `.claude/docs/spec/a2ui-message-lifecycle.spec.md` | meta-line,produce,session | no |
| `.claude/docs/spec/a2ui-runtime.spec.md` | produce,session | no |
| `.claude/docs/spec/a2ui-streaming-pipeline.spec.md` | produce | no |
| `.claude/docs/spec/a2ui-training-corpus.spec.md` | session | no |
| `.claude/docs/spec/agent-model.spec.md` | meta-line,produce,session | no |
| `.claude/docs/spec/app-surfaces-m2.spec.md` | produce | no |
| `.claude/docs/spec/capability-availability-tagging.spec.md` | produce,session | no |
| `.claude/docs/spec/chart-family.spec.md` | produce | no |
| `.claude/docs/spec/code-prose.spec.md` | produce | no |
| `.claude/docs/spec/color-picker.spec.md` | produce | no |
| `.claude/docs/spec/command-modal.spec.md` | produce | no |
| `.claude/docs/spec/content-family.spec.md` | produce,session | no |
| `.claude/docs/spec/devtools-harness.spec.md` | meta-line,produce,session | no |
| `.claude/docs/spec/feed-family.spec.md` | produce | no |
| `.claude/docs/spec/follow-the-change.spec.md` | produce | no |
| `.claude/docs/spec/genui-surface.spec.md` | meta-line,produce,session | no |
| `.claude/docs/spec/identity-mock-transport.spec.md` | produce,session | no |
| `.claude/docs/spec/mcp-agent-config.spec.md` | produce | no |
| `.claude/docs/spec/multi-select-field.spec.md` | session | no |
| `.claude/docs/spec/nav-rail-family.spec.md` | produce | no |
| `.claude/docs/spec/persona-catalog-composition.spec.md` | produce,session | no |
| `.claude/docs/spec/renderer-structural-resend.spec.md` | produce | no |
| `.claude/docs/spec/response-type-selection.spec.md` | meta-line,produce,session | no |
| `.claude/docs/spec/router.spec.md` | produce,session | no |
| `.claude/docs/spec/saas-data-utilities.spec.md` | produce | no |
| `.claude/docs/spec/saas-data-workbench.spec.md` | produce,session | no |
| `.claude/docs/spec/shell-archetypes-m5.spec.md` | produce | no |
| `.claude/docs/spec/site-command-search.spec.md` | produce,session | no |
| `.claude/docs/spec/theme-provider.spec.md` | produce | no |
| `.claude/docs/spec/toolbar.spec.md` | produce | no |
| `scripts/publish/publish-packages.test.mjs` | meta-line,produce | no |
| `site/gallery.browser.test.ts` | produce,session | no |
| `site/lib/a2ui-activity.test.ts` | meta-line,produce | no |
| `site/lib/a2ui-gallery.browser.test.ts` | produce | no |
| `site/lib/admin-live-runner.test.ts` | meta-line,produce,session | no |
| `site/lib/arena-replay.test.ts` | produce | no |
| `site/lib/build-css.test.ts` | produce | no |
| `site/lib/command-palette.browser.test.ts` | session | no |
| `site/lib/command-palette.test.ts` | session | no |
| `site/lib/doc-page.browser.test.ts` | produce | no |
| `site/lib/flow-chrome.test.ts` | meta-line | no |
| `site/lib/genui-line.test.ts` | meta-line | no |
| `site/lib/identity-mock-transport-prod-bundle.test.ts` | produce | no |
| `site/lib/identity-mock-transport.test.ts` | produce,session | no |
| `site/lib/light-dark-minify.test.ts` | produce | no |
| `site/lib/live-proxy-transport.test.ts` | session | no |
| `site/lib/plan-runner.test.ts` | meta-line,session | no |
| `site/lib/sitemap.test.ts` | produce | no |
| `site/lib/team-agent-card.test.ts` | produce | no |
| `site/lib/theme-provider-build-fixture.test.ts` | produce | no |
| `site/lib/zip-writer.test.ts` | produce | no |
| `site/pages/a2a-tic-tac-toe.live.test.ts` | produce | no |
| `site/pages/a2ui-agent.test.ts` | meta-line,produce | no |
| `site/pages/a2ui-chat.effort-wiring.test.ts` | produce | no |
| `site/pages/a2ui-chat.test.ts` | meta-line,produce | no |
| `site/pages/a2ui-live-conversation.browser.test.ts` | produce,session | no |
| `site/pages/a2ui-live.ask-lifecycle.test.ts` | meta-line,produce | no |
| `site/pages/a2ui-live.effort-wiring.test.ts` | produce | no |
| `site/pages/a2ui-live.planner.test.ts` | meta-line | no |
| `site/pages/account-settings.browser.test.ts` | session | no |
| `site/pages/agent-admin-app-team.test.ts` | produce | no |
| `site/pages/agent-admin-app.browser.test.ts` | produce,session | no |
| `site/pages/agent-admin-app.test.ts` | meta-line,produce,session | no |
| `site/pages/agent-admin-debug-export.test.ts` | produce,session | no |
| `site/pages/agent-admin-persona-file.test.ts` | produce | no |
| `site/pages/agent-schema.test.ts` | produce | no |
| `site/pages/breadcrumb-demo.browser.test.ts` | produce | no |
| `site/pages/command-modal-demo.browser.test.ts` | produce | no |
| `site/pages/credentials.browser.test.ts` | produce | no |
| `site/pages/devtools-harness.test.ts` | produce,session | no |
| `site/pages/drill-demo.browser.test.ts` | produce | no |
| `site/pages/gen-ui-live-narrow.browser.test.ts` | produce | no |
| `site/pages/gen-ui-live.browser.test.ts` | produce,session | no |
| `site/pages/gen-ui-live.live-failure.test.ts` | meta-line,produce | no |
| `site/pages/gen-ui-live.test.ts` | produce,session | no |
| `site/pages/onboarding.browser.test.ts` | session | no |
| `site/pages/otp-signin.browser.test.ts` | session | no |
| `site/pages/persona-library-pattern.test.ts` | produce | no |
| `site/pages/service-card-demo.browser.test.ts` | produce | no |
| `site/pages/textarea-demo.browser.test.ts` | produce | no |
| `site/pages/workbench.browser.test.ts` | session | no |

## Plan 2

| Flagged test | Matched basename | Known miss |
|---|---|---|
| `test/figma/binder.mjs` | bundle,tonal,ui | no |
| `test/figma/migrations.mjs` | FROZEN,ui | no |
| `test/figma/plugin.mjs` | bundle,tonal,ui | no |
| `test/figma/style-plan.mjs` | ui | no |
| `test/gate-report.mjs` | tonal | no |
| `test/mcp/brand-kit-merged-core.mjs` | ui | no |
| `test/mcp/brand-kit-merged.mjs` | ui | no |
| `test/mcp/brand-kit.mjs` | tonal,ui | no |
| `test/mcp/core.mjs` | tonal,ui | no |
| `test/mcp/describe-eval.mjs` | bundle,ui | no |
| `test/mcp/describe-kit-core.mjs` | ui | no |
| `test/mcp/describe-mcp-core.mjs` | ui | no |
| `test/mcp/describe-mcp-package.mjs` | describe-mcp-assets,ui | no |
| `test/mcp/describe-rubric.mjs` | ui | no |
| `test/mcp/png-swatch-board.mjs` | tonal,ui | no |
| `test/plugin/color-tokens.mjs` | ui | no |
| `test/plugin/geometry-tokens.mjs` | ui | no |
| `test/plugin/hosted-pack.mjs` | ui | no |
| `test/plugin/manifest.mjs` | bundle,ui | no |
| `test/plugin/typography-tokens.mjs` | ui | no |
| `test/repo/branding.mjs` | describe-mcp-assets,ui | no |
| `test/repo/citations.mjs` | tonal,ui | no |
| `test/repo/control-text.mjs` | ui | no |
| `test/repo/doc-mutation-lane.mjs` | ui | no |
| `test/repo/dom-charts.mjs` | ui | no |
| `test/repo/em-dash.mjs` | bundle,describe-mcp-assets,ui | no |
| `test/repo/gate-report.mjs` | ui | no |
| `test/repo/ui-polish.mjs` | ui | no |
| `test/smoke/launcher.mjs` | ui | no |
| `test/smoke/smoke.mjs` | bundle,layers,ui | no |
| `test/ui/charts.mjs` | ui | no |
| `test/ui/counts.mjs` | bundle | no |
| `test/ui/persist.mjs` | layer-pins,layers,tonal,ui | no |
| `test/ui/poster-strip.mjs` | ui | no |
| `test/ui/zip.mjs` | ui | no |

## Control

| Flagged test | Matched basename | Known miss |
|---|---|---|
| `.claude/docs/spec/a2ui-chat.spec.md` | agent-transport | no |
| `.claude/docs/spec/a2ui-live-agent.spec.md` | anthropic | no |
| `.claude/docs/spec/app-surfaces-m2.spec.md` | agent-transport | no |
| `.claude/docs/spec/capability-availability-tagging.spec.md` | agent-transport | no |
| `.claude/docs/spec/devtools-harness.spec.md` | agent-transport | no |
| `.claude/docs/spec/identity-mock-transport.spec.md` | agent-transport | no |
| `site/lib/feed-live-transport.test.ts` | anthropic | no |
| `site/lib/live-proxy-transport.test.ts` | anthropic | no |
| `site/lib/provider-mode-selection.test.ts` | anthropic | no |
| `site/pages/a2a-artifact-feed-live.browser.test.ts` | anthropic | no |
| `site/pages/a2ui-agent.test.ts` | agent-transport | no |
| `site/pages/a2ui-chat.effort-wiring.test.ts` | anthropic | no |
| `site/pages/a2ui-live.effort-wiring.test.ts` | anthropic | no |
| `site/pages/gen-ui-live.live-picker-wiring.test.ts` | anthropic | no |
