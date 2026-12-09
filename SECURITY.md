# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `0.1.x` | Yes |

## Security Guarantees

Qualixar Browse is designed to fail closed:
- Runtime downloads require HTTPS-only redirects and exact SHA-256 verification.
- URL inputs are restricted to `http://` and `https://`.
- Job identifiers are strictly validated to prevent path traversal.
- Chrome profiles never receive forbidden automation flags (`--enable-automation`, `--headless`, `--use-mock-keychain`, `--remote-debugging-pipe`) and never read or copy your everyday personal browser profile.
- CAPTCHAs, 2FA prompts, and login walls always pause execution and hand control to the human user.

## Reporting a Vulnerability

Please report security issues privately using GitHub Security Advisories at:
https://github.com/qualixar/qualixar-browse/security/advisories/new

Include reproduction steps, affected OS/Python version, and impact. Please avoid opening public issues for undisclosed vulnerabilities.
