"""GitHub App permission names taken from the installation-token REST schema.

Source reviewed 2026-12-08:
https://docs.github.com/en/rest/apps/apps
API version header documented by GitHub: 2026-03-10.

The "Repository creation" UI permission did not appear as its own key in that
schema. Do not invent a key for it.
"""

from __future__ import annotations

# Levels narrower than the usual read/write pair.
PERMISSION_LEVELS = {
    "workflows": frozenset({"write"}),
    "organization_copilot_requests": frozenset({"read"}),
    "organization_events": frozenset({"read"}),
    "organization_plan": frozenset({"read"}),
    "profile": frozenset({"write"}),
    "repository_projects": frozenset({"read", "write", "admin"}),
    "organization_custom_properties": frozenset({"read", "write", "admin"}),
    "organization_external_properties_for_repos": frozenset({"read", "write", "admin"}),
    "organization_projects": frozenset({"read", "write", "admin"}),
    "enterprise_custom_properties_for_organizations": frozenset({"read", "write", "admin"}),
}

DEFAULT_LEVELS = frozenset({"read", "write"})

REPOSITORY_PERMISSIONS = frozenset({
    "actions",
    "administration",
    "artifact_metadata",
    "attestations",
    "checks",
    "code_quality",
    "codespaces",
    "contents",
    "dependabot_secrets",
    "deployments",
    "discussions",
    "environments",
    "issues",
    "merge_queues",
    "metadata",
    "packages",
    "pages",
    "pull_requests",
    "repository_custom_properties",
    "repository_hooks",
    "repository_projects",
    "secret_scanning_alerts",
    "secrets",
    "security_events",
    "single_file",
    "statuses",
    "vulnerability_alerts",
    "workflows",
    "interaction_limits",
})

# Granted only when listed in explicit_approvals. These are the elevations
# called out for least privilege, plus every non-repository permission.
APPROVAL_REQUIRED = frozenset({
    "administration",
    "secrets",
    "dependabot_secrets",
    "workflows",
    "interaction_limits",
})

ORGANIZATION_PERMISSIONS = frozenset({
    "members",
    "organization_administration",
    "organization_custom_roles",
    "organization_custom_org_roles",
    "organization_custom_properties",
    "organization_copilot_seat_management",
    "organization_copilot_agent_settings",
    "organization_copilot_requests",
    "organization_external_properties_for_repos",
    "organization_announcement_banners",
    "organization_events",
    "organization_hooks",
    "organization_personal_access_tokens",
    "organization_personal_access_token_requests",
    "organization_plan",
    "organization_projects",
    "organization_packages",
    "organization_secrets",
    "organization_self_hosted_runners",
    "organization_user_blocking",
    "custom_properties_for_organizations",
})

ACCOUNT_PERMISSIONS = frozenset({
    "email_addresses",
    "followers",
    "git_ssh_keys",
    "gpg_keys",
    "profile",
    "starring",
})

ENTERPRISE_PERMISSIONS = frozenset({
    "enterprise_custom_properties_for_organizations",
})

KNOWN_PERMISSIONS = (
    REPOSITORY_PERMISSIONS
    | ORGANIZATION_PERMISSIONS
    | ACCOUNT_PERMISSIONS
    | ENTERPRISE_PERMISSIONS
)

# metadata:read is documented as repository metadata access and is commonly
# present on installation tokens even when a caller asked only for another
# repository permission. Any other extra permission fails closed.
IMPLICIT_TOKEN_PERMISSIONS = {"metadata": "read"}

LEVEL_RANK = {"read": 1, "write": 2, "admin": 3}


def allowed_levels(name: str) -> frozenset[str]:
    return PERMISSION_LEVELS.get(name, DEFAULT_LEVELS)


def requires_approval(name: str) -> bool:
    return (
        name in APPROVAL_REQUIRED
        or name in ORGANIZATION_PERMISSIONS
        or name in ACCOUNT_PERMISSIONS
        or name in ENTERPRISE_PERMISSIONS
    )
