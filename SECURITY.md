# Security Policy

## Supported Versions

This repository uses semantic versioning (`MAJOR.MINOR.PATCH`) with the root `VERSION`
file as the source of truth.

Security fixes are provided for the latest minor release of the active major line only.
Upgrade to the newest release before reporting an issue that may already be fixed.

| Version | Supported          |
| ------- | ------------------ |
| 2.x (latest minor) | :white_check_mark: |
| < 2.0   | :x:                |

## Reporting a Vulnerability

**Do not open a public GitHub issue, discussion, or pull request for a vulnerability
that could be exploited.** Report it privately instead:

1. Open the repository's **Security** tab.
2. Choose **Report a vulnerability** (GitHub private vulnerability reporting).
3. Fill in the advisory form.

Include:

- A clear description of the issue
- Steps to reproduce
- Potential impact
- Affected version (from the `VERSION` file)

Hardening suggestions that are not exploitable (for example configuration defaults,
documentation, or defense-in-depth ideas) may be filed as regular issues.

## Response Expectations

- Acknowledgement of a private report within 5 business days.
- An initial assessment (accepted, needs more information, or declined) within
  10 business days.
- Fixes for accepted reports ship in a patch or minor release; the advisory is
  published after the release so that deployments can upgrade first.
