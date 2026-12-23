# Lifecycle

Use this file when the user is changing, suspending, or removing an app that this skill already provisioned. Creating the first app stays in [GITHUB-APPS.md](GITHUB-APPS.md).

Ask before each change. Record the result in the session note. Do not put key material in the note.

## Add a role

Repeat registration for the new role only. Append a role object to the config outside the repository. Do not add permissions to an existing app to avoid creating a second one, unless the user explicitly wants one app to hold both duties. The default remains one app per duty.

## Add or remove a repository

Change the installation's selected repositories in GitHub, then update `repositories` in that role's config. Confirm with `verify-installation`. Removing a repository from the installation is the control that matters. Deleting it only from the config does not remove access if a later token is requested without the `repositories` limit. The reference utility always sends the configured list. An empty list is rejected so a token cannot silently cover every repository on the installation.

GitHub also documents `DELETE /user/installations/{installation_id}/repositories/{repository_id}` for a selected-repository installation. The authenticated user needs admin on that repository. Prefer the UI unless the user asks for the API.

## Change permissions

1. Explain the new permission using [PERMISSIONS.md](PERMISSIONS.md), including what else that level allows.
2. Wait for the user to approve the permission by name.
3. Edit the app.
4. Tell the installation owner to approve the prompt. Access does not change until they do.
5. Add the name to `explicit_approvals` when the reference utility requires it.
6. Run `verify-installation` and confirm the returned map.

## Rotate a key

Follow [CREDENTIAL-SECURITY.md](CREDENTIAL-SECURITY.md). Keep the old key until `verify-app` succeeds with the new one.

## Revoke a token

`DELETE /installation/token` revokes the installation token used to call it. It does not revoke every token the app has minted. The reference CLI does not print tokens, so it does not offer a copy-paste revoke command. A human who holds a token outside chat can revoke that token locally without sending it to the agent.

Suspending the installation is the control that blocks further API use. See the exposure steps in the credential document.

## Suspend, unsuspend, or remove

| Action | API | Effect |
|--------|-----|--------|
| Suspend | `PUT /app/installations/{installation_id}/suspended` with a JWT | GitHub documents a block on that installation's API and webhooks. Response 204 |
| Unsuspend | `DELETE /app/installations/{installation_id}/suspended` with a JWT | Removes the suspension. Response 204 |
| Uninstall | `DELETE /app/installations/{installation_id}` with a JWT | Response 202. GitHub recommends suspend when the intent is temporary |

Deleting the GitHub App registration is a separate settings action from uninstalling it. Do not delete an app that other repositories still use. After removal, delete the local PEM and remove the role from the config.

## Periodic review

On a cadence the user chooses, re-run `verify-installation` and compare permissions and repository full names with the handoff. Confirm the app is still absent from bypass lists. Confirm keys that are no longer used are deleted. GitHub allows up to 25 keys; unused keys should not accumulate.

## Handoff

Use the template in [EXAMPLES.md](EXAMPLES.md). It records identifiers and locations, not secrets.
