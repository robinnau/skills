import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { StageRecord } from '../types'

const STAGE_SCRIPT = 'stage.sh'

const record = atom({ plugin: 'skills', key: 'stageRecord' } as const, null, {
  shape: 'record-1',
})

type Gate = { label: string; after: string; isUsers: boolean }

const GATES: Gate[] = [
  { label: 'spec agreed', after: 'prototype', isUsers: false },
  { label: 'local test', after: 'verify', isUsers: true },
  { label: 'merge', after: 'ship', isUsers: true },
]

export const parseRecord = (shown: string, stages: string[]): StageRecord | null => {
  const values = new Map<string, string>()
  for (const line of shown.split('\n')) {
    const at = line.indexOf(': ')
    if (at > 0) {
      values.set(line.slice(0, at), line.slice(at + 2))
    }
  }
  const ticket = values.get('ticket') ?? ''
  const stage = values.get('stage') ?? ''
  if (ticket === '' || !stages.includes(stage)) {
    return null
  }

  return {
    ticket,
    stage,
    stages,
    ticketUrl: values.get('ticket-url') ?? '',
    branch: values.get('branch') ?? '',
    testUrl: values.get('test-url') ?? '',
    prUrl: values.get('pr-url') ?? '',
    next: values.get('next') ?? '',
  }
}

const runStage = async ($: EngineInterface, command: string) => {
  const script = `${$.plugin.root}/skills/work/${STAGE_SCRIPT}`
  const { exitCode, stdout, stderr } = await $.process.run([script, command], {
    env: await $.process.hookEnv(),
  })
  if (exitCode !== 0) {
    throw new Error(`${STAGE_SCRIPT} ${command} exited ${exitCode}: ${stdout}${stderr}`)
  }

  return stdout
}

const refresh = async ($: EngineInterface) => {
  const found = await Promise.all([runStage($, 'show'), runStage($, 'stages')])
    .then(([shown, stages]) => parseRecord(shown, stages.split('\n').filter(s => s !== '')))
    .catch((cause: unknown) => {
      $.ui.log(`stage-row: ${String(cause)}`, { to: 'debug' })

      return null
    })
  if (JSON.stringify(await read($, record)) !== JSON.stringify(found)) {
    await update($, record, () => found)
  }
}

type Step = { text: string; color?: 'success' | 'warning'; isBold?: boolean; isDim?: boolean }

export const track = (held: StageRecord): Step[] => {
  const current = held.stages.indexOf(held.stage)
  const steps: Step[] = []
  held.stages.forEach((stage, position) => {
    if (position < current) {
      steps.push({ text: `✓ ${stage}`, color: 'success' })
    } else if (position === current) {
      steps.push({ text: `▶ ${stage}`, isBold: true })
    } else {
      steps.push({ text: `· ${stage}`, isDim: true })
    }
    for (const gate of GATES.filter(g => g.after === stage)) {
      if (position < current) {
        steps.push({ text: `◆ ${gate.label}`, color: 'success' })
      } else if (position === current && gate.isUsers) {
        steps.push({ text: `◆ ${gate.label}: yours`, color: 'warning', isBold: true })
      } else {
        steps.push({ text: `◇ ${gate.label}`, isDim: true })
      }
    }
  })

  return steps
}

export const headline = (held: StageRecord) =>
  `${held.ticket} · ${held.stages.indexOf(held.stage) + 1}/${held.stages.length} ${held.stage}`

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    await refresh($)

    return started
  })

  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const ran = await next(e)
    if (e.command.includes(STAGE_SCRIPT)) {
      await refresh($)
    }

    return ran
  }).catch(($, e, next) => next(e))

  on('turn.complete', async ($, e, next) => {
    const completed = await next(e)
    await refresh($)

    return completed
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const held = await read($, record)
    if (e.props.hasSurvey || held === null) {
      return next(e)
    }
    const { Box, Link, Text } = $.ui.resolve(e)
    const links = [
      { key: 'ticket', label: 'Ticket', href: held.ticketUrl },
      { key: 'test', label: 'Test', href: held.testUrl },
      { key: 'pr', label: 'PR', href: held.prUrl },
    ].filter(link => link.href !== '')

    return (
      <Box flexDirection="column">
        <Box flexDirection="row" justifyContent="space-between" gap="sm">
          <Text bold>{headline(held)}</Text>
          <Box flexDirection="row" gap="sm">
            {links.map(link => (
              <Link key={link.key} href={link.href} label={link.label} />
            ))}
          </Box>
        </Box>
        <Box flexDirection="row" flexWrap="wrap" gap="sm">
          {track(held).map(step => (
            <Text color={step.color} bold={step.isBold} dimColor={step.isDim}>
              {step.text}
            </Text>
          ))}
        </Box>
        {held.next === '' ? null : <Text dimColor>Next: {held.next}</Text>}
      </Box>
    )
  })
}
