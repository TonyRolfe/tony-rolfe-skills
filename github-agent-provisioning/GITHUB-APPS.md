# Register and install a GitHub App

Present one numbered step, then stop. Repeat the relevant steps for each role the user approved. Skip roles they did not ask for.

The person registering the app must be allowed to create apps on that account. GitHub documents registration under a personal account, an organization the person owns, or an organization that has made them an app manager. A user or organization can register up to 100 GitHub Apps.

## Names and credentials

Use these words exactly. Do not substitute one for another.

| Term | What it is | How it is learned |
|------|------------|-------------------|
| App name | Display name, at most 34 characters, unique on that host | Chosen in the registration form |
| Slug | Stable identifier used in the bot login | `slug` from `GET /app`. Not assumed from the display name |
| App ID | Numeric application ID | App settings, or `id` from `GET /app` |
| Client ID | Identifier GitHub recommends as the JWT `iss` claim. Also accepted: the application ID | App settings, or `client_id` from `GET /app` |
| Installation ID | Numeric ID of one installation on a user, organization, or enterprise | Installation URL or `GET /app/installations` |
| Bot login | `{slug}[bot]` | Derived from the verified slug, then confirmed with `GET /users/{slug}[bot]` |
| Bot user ID | Numeric user ID of that bot | `id` from the user response. If the call 404s, leave the ID unknown |
| Private key | PKCS#1 PEM. GitHub stores only the public half | Downloaded once when the key is generated |
| JWT | RS256 assertion, at most 10 minutes, used as the app itself | Minted by the reference utility. Never print it |
| Installation access token | Token for one installation. GitHub documents a one-hour lifetime | Minted by the reference utility. Never print it |

GitHub documents that the app name is shown after lowercasing, replacing spaces with `-`, and replacing special characters. Example from the registration document: `My APp Näme` is shown as `my-app-name`. A later rename or a collision can make the slug differ from a hand-built guess. Always read `slug`.

Starting 27 April 2026, GitHub began rolling out installation tokens shaped like `ghs_APPID_JWT`. Do not assume a token is 40 characters.

## Registration steps

1. Open the account that will own the app. Personal account: profile menu, Settings, Developer settings, GitHub Apps. Organization: organization Settings, Developer settings, GitHub Apps. Enterprise Server uses the same path on that host.
2. Choose **New GitHub App**.
3. Set the name. Suggest `{org}-{role}-agent` shortened to 34 characters or fewer, using only characters the user accepts. Confirm the name is unique. Do not reuse a human username.
4. Description: one sentence naming the role, for example "Opens pull requests for development tasks. Cannot edit workflow files."
5. Homepage URL: ask the user for a URL they control. If they have none, GitHub allows the URL of the owning account. Do not invent a URL.
6. Leave callback URL empty. Do not select "Request user authorization (OAuth) during installation" or device flow. This design uses installation tokens, not user-to-server tokens.
7. Leave the setup URL empty.
8. Under webhook, clear **Active**. The reference utility does not receive webhooks. Enable webhooks only if the user describes an event-driven workflow, and then require a secret and SSL verification. Do not invent a webhook URL.
9. Set repository permissions from the approved row in [PERMISSIONS.md](PERMISSIONS.md). Leave every other repository permission at No access.
10. Leave organization, account, and enterprise permissions at No access unless this session already contains an explicit approval for a named permission.
11. Under "Where can this GitHub App be installed?", choose **Only on this account** unless the user explicitly wants the app installable elsewhere. State that "Any account" lets other accounts install it.
12. Create the app only after the user says to create it.
13. On the app page, record the App ID and Client ID in the session note. Do not record a client secret. This design does not use one. If a client secret was generated, tell the user to store it outside the chat and outside Git, or to delete it if it is unused.
14. Generate a private key only after the user says to. GitHub downloads a PEM once. GitHub documents PKCS#1 (`BEGIN RSA PRIVATE KEY`) and a maximum of 25 keys. Keys do not expire until deleted.
15. Do not open the PEM in the chat, in an editor that syncs file contents to an AI service, or in a repository. Move it with [CREDENTIAL-SECURITY.md](CREDENTIAL-SECURITY.md).
16. Optional fingerprint check, which prints a hash, not the key. Compare it with the fingerprint on the app's key list:

```bash
openssl rsa -in /absolute/path/to/key.pem -pubout -outform DER | openssl sha256 -binary | openssl base64
```

The reference `doctor` command prints the same fingerprint after the key file is mode `600` and outside every Git work tree.

## Install

17. Install the app on the owning account. Prefer **Only select repositories**. Selecting all repositories gives the installation every current and future repository that policy allows. The reference utility fails a later check when `repository_selection` is `all` unless `explicit_approvals` contains `all_repositories`.
18. Record the installation ID from the installation URL (`/settings/installations/<id>` or the organization equivalent) or from `list-installations` after the key is stored. Do not guess.
19. After [AUTHENTICATION.md](AUTHENTICATION.md) is configured, run `verify-app`, `verify-installation`, and `show-bot`. Record slug, bot login, and bot user ID only from those responses.
20. If `show-bot` reports `confirmed: false`, the login was only derived. Leave the numeric ID blank.

## After the first app

Ask whether to provision another role now or later. Later provisioning repeats this file. It does not require editing the first app's permissions.
