export type StageRecord = {
  ticket: string
  stage: string
  stages: string[]
  ticketUrl: string
  branch: string
  testUrl: string
  prUrl: string
  next: string
}

declare module 'claude-code' {
  interface PluginState {
    skills: { stageRecord: Shaped<StageRecord | null> }
  }
}
