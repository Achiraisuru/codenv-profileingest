# Security policy

## Supported versions

Security fixes are applied to the latest version on the `main` branch. Projects
created from this template do not receive them automatically, so apply relevant
fixes to your own copy.

## Reporting a vulnerability

Do not report vulnerabilities in public issues, discussions or pull requests.

[Report the vulnerability privately](https://github.com/Achiraisuru/codenv-profileingest/security/advisories/new)
through GitHub, and include:

- a description of the vulnerability and its impact
- the steps to reproduce it
- the affected files or endpoints
- a suggested fix, if you have one

Do not include real credentials or personal data. Please keep the details private
until a fix is available.

## Scope

Reports about the code in this repository are in scope, such as:

- bypassing the question limits
- exposing credentials, visitor IP addresses or internal error details
- prompt injection that causes harm beyond an incorrect or off-topic answer

The following are out of scope:

- vulnerabilities in Gemini, Vercel, Neon or other third-party services, which
  should be reported to the provider
- public access to the query endpoints, or to indexed portfolio content. Both are
  [public by design](README.md#security)
- deployments maintained by other people
