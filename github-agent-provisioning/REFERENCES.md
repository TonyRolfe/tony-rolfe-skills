# Sources

Reviewed 2026-12-08. Re-check these pages when a GitHub or agent-application behavior matters, especially on Enterprise Server.

## Agent skills

- https://agentskills.io/specification
- https://cursor.com/docs/skills (English docs index: https://cursor.com/docs). The skills page reviewed was the published Cursor documentation, including https://cursor.com/fr/docs/skills.
- https://code.claude.com/docs/en/skills
- https://developers.openai.com/blog/eval-skills
- https://developers.openai.com/api/docs/guides/tools-skills
- https://developers.openai.com/api/reference/cli
- https://code.visualstudio.com/docs/agents/reference/agent-skills-reference
- https://code.visualstudio.com/docs/agent-customization/agent-skills
- https://docs.github.com/en/copilot/concepts/customizations/agent-skills
- https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills

IBM Bob skill directories were not found in public product documentation. The `~/.bob/skills` layout is the convention already used by this repository.

## GitHub Apps

- https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app
- https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app
- https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-json-web-token-jwt-for-a-github-app
- https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app
- https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/managing-private-keys-for-github-apps
- https://docs.github.com/en/apps/creating-github-apps/about-creating-github-apps/best-practices-for-creating-a-github-app
- https://docs.github.com/en/rest/apps/apps
- https://docs.github.com/en/rest/apps/installations
- https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps

API examples on those pages used `X-GitHub-Api-Version: 2026-03-10`.

## Unverified on purpose

- A REST key named for the "Repository creation" UI permission. It was not in the installation-token schema reviewed.
- Windows Credential Manager as storage for an arbitrary PEM.
- Linux `secret-tool` behavior on machines where it is not installed.
- The noreply email address of a GitHub App bot.
- PowerShell script behavior. The scripts were written and not executed.
- Any GitHub Enterprise Server version the user has not named.
- IBM Bob product flags and sandbox behavior.
