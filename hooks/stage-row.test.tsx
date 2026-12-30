import { expect, test } from 'claude-code/testing'

const ROW = {
  plugin: 'skills',
  component: 'AbovePrompt',
  props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 20 },
} as const

const STAGES = 'shape\nprototype\nimplement\nverify\nship\n'

const RECORDED = [
  'ticket: ACM-42',
  'stage: verify',
  'index: 4',
  'total: 5',
  'ticket-url: https://acme.atlassian.net/browse/ACM-42',
  'branch: feature/ACM-42',
  'test-url: http://localhost:4200',
  'next: the user tests it locally',
  'updated: 2026-12-17 10:00',
  'file: /tmp/work-status/s1.md',
  '',
].join('\n')

const stageScript = (show: string) => (_: unknown, e: { argv: readonly string[] }) => ({
  value: {
    exitCode: 0,
    stdout: e.argv[1] === 'stages' ? STAGES : show,
    stderr: '',
  },
})

const start = async ($: any, on: any, show: string) => {
  on('process.hookEnv', () => ({ value: { CLAUDE_CODE_SESSION_ID: 's1' } }))
  on('process.run', stageScript(show))
  on('session.start', (_: unknown, e: { cwd: string }) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
}

test('a session that ran stage.sh set shows its stage, gates and links', async ($, on) => {
  await start($, on, RECORDED)

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...ROW, surface })

    expect((await ui.find({ type: 'Text', text: /ACM-42/ }))?.text).toBe('ACM-42 · 4/5 verify')
    expect((await ui.find({ type: 'Text', text: /implement/ }))?.text).toBe('✓ implement')
    expect((await ui.find({ type: 'Text', text: /spec agreed/ }))?.text).toBe('◆ spec agreed')
    expect((await ui.find({ type: 'Text', text: /local test/ }))?.text).toBe('◆ local test: yours')
    expect((await ui.find({ type: 'Text', text: /merge/ }))?.text).toBe('◇ merge')
    expect((await ui.find({ type: 'Text', text: /Next/ }))?.text).toBe('Next: the user tests it locally')
    expect((await ui.find({ type: 'Link', text: /Ticket/ }))?.text).toBe('Ticket')
    expect((await ui.find({ type: 'Link', text: /Test/ }))?.text).toBe('Test')
    expect(await ui.find({ type: 'Link', text: /PR/ })).toBeUndefined()
    await ui.unmount()
  }
})

test('a session without a recorded stage shows nothing', async ($, on) => {
  await start($, on, 'none: no stage recorded for this session\n')

  const ui = await $.ui.mount({ ...ROW, surface: 'desktop' })

  expect(await ui.find({ type: 'Text', text: /shape/ })).toBeUndefined()
  await ui.unmount()
})

test('the row appears once the session runs stage.sh set', async ($, on) => {
  let shown = 'none: no stage recorded for this session\n'
  on('process.hookEnv', () => ({ value: { CLAUDE_CODE_SESSION_ID: 's1' } }))
  on('process.run', (_, e) => stageScript(shown)(_, e))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.call', () => ({ result: {} }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  shown = RECORDED
  await $.tool.call({ tool: 'Bash', command: 'skills/work/stage.sh set --ticket ACM-42 --stage verify' })
  const ui = await $.ui.mount({ ...ROW, surface: 'desktop' })

  expect((await ui.find({ type: 'Text', text: /ACM-42/ }))?.text).toBe('ACM-42 · 4/5 verify')
  await ui.unmount()
})
