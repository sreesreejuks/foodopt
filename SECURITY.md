# Security and privacy

## Report a vulnerability

Use [Report a vulnerability](https://github.com/sreesreejuks/foodopt/security/advisories/new) if private reporting is enabled. Otherwise ask the maintainer to enable it using a public issue containing only that request. Keep details private. Include the affected commit, impact and a minimal synthetic reproduction. Do not send login details, account identifiers or raw service logs.

## Before making a fork or repository public

Review all branches, pull requests, past commits and workflow logs. Run these locally in a full clone. Keep the output private. Confirm author and committer email addresses are suitable for publication. New examples do not remove historical versions.

```shell
git log --all --format="%an <%ae> | %cn <%ce>"
git log --all --name-status
git status --ignored --short
```

## Protect local data

- The Python tools need no credentials. Keep OAuth, mobile verification and account access in your approved client. Never share tokens, OTPs or redirect URLs. Revoke access at the provider if credentials leak.
- Session, menu and quote JSON files can hold cart IDs and pricing. The local history database stores timestamps, menu keys, prices, coupons, charges and amounts paid. These files are unencrypted. Protect the device and its backups. Delete temporary files after failed or interrupted runs. Delete the database only if you intend to erase local history.
- Git ignores local files by convention. Check staged changes before every push. Ignore rules do not remove previously tracked files. Never publish screenshots of addresses or raw cart responses.
- A client can send information to external services. Inspect permissions and tool calls. Keep manual approval on and disable checkout. Treat remote content as untrusted input. Stop if a tool requests payment or unexpected data.
- Review third-party packages before running them. The automated tests use synthetic inputs and need no live provider, paid account or secrets.
