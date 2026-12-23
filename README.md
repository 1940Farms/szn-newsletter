# SZN Roundup

Builds and sends the SZN Spice Co. Tuesday and Friday email at about 10 AM Toronto time. It runs on GitHub, with no computer on and no approval step.

- **Recipe:** the newest live recipe on sznspiceco.com that hasn't been featured.
- **Instagram:** the three newest live recipe posts that haven't been featured, with their exact links.
- **Checks:** every link and image, every section showing, unsubscribe link present, no repeats. If one fails, nothing is sent and the run shows as failed.
- **Sending:** Zoho Marketing Automation, to the segment in `config.json` only.

**Stop sending:** in Settings, Secrets and variables, Actions, Variables, set `SEND_ENABLED` to `false`.
**Test it:** Actions, SZN newsletter, Run workflow. `test` uses sample posts, `draft` makes a Zoho draft. Neither sends.

Keys live in GitHub Actions secrets. `history.json` is the record of past issues.
