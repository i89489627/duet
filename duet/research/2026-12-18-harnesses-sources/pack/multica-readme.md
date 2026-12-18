[excerpts of multica-readme.md; full file 20746 chars; keywords: execution log, review gate, inbox, usage, steer, retr]
</p>

- **[Execution log](https://multica.ai/docs/tasks) →** Replay every tool call, command, and error, timestamped.
- **[Steer a running agent](https://multica.ai/docs/providers#steer-a-running-run) →** Reply while it works and the message lands in the current run, not the next one. Claude Code, Codex, Cursor Agent, Grok, Hermes, Kiro, MiniMax Code, Pi, and Antigravity today.
- **Usage analytics →** See what each run cost, per agent and per issue.
- **[Review gates](https://multica.ai/docs/issues) →** Work lands in review, not in main. You decide what ships.
- **[Inbox](https://multica.ai/docs/inbox) →** Get pinged when an agent needs a call, not for every step.
- **[Retries and timeouts](https://multica.ai/docs/tasks#failures-and-automatic-retries) →** Failed runs retry on their own, or stop and tell you why.

## Make it yours.
Gemini CLI is not supported; it was removed from the built-in tools.

How they differ — models, MCP, session resume, steering, and skills — is in
[Supported AI coding tools](https://multica.ai/docs/providers). Installing and authenticating them:
[Install an agent runtime](https://multica.ai/docs/install-agent-runtime).