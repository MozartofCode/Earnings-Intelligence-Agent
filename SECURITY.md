# Security policy

## Reporting a vulnerability

Please report security issues privately through GitHub: **Security → Report a vulnerability** on this repository. Do not open a public issue. You should get a reply within a week.

Relevant issues include: a script that could leak an API key or the `SEC_USER_AGENT` contact, unsafe handling of downloaded filing text, or report HTML that could execute injected script.

## Supported versions

Only the latest release is supported. Update with `claude plugin update earnings-desk@earnings-desk`, or download the latest Claude.ai zips from Releases.

## Keys and privacy

API keys are read from environment variables and are never written to reports or the cache. Never paste keys into a chat or commit a `.env` file.
