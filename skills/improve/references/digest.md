# Digest of things to ask

One open issue per repo, titled `improve: to ask`, with a box for each candidate that waits on a user decision: `- [ ] <title>: <evidence>; <what to decide>`. Append each new one (read the body, then `gh issue edit --body-file`; create the issue if it is missing). The user ticks what they approve.

- A ticked box is an approved candidate: it enters the search like any open issue, and the rule on user choices no longer excludes it. When its round is merged, remove its line.
- On a public repo the digest is public: undisclosed vulnerabilities and exposed secrets stay in the local log.
- With `issue-first: no`, open no digest issue: keep the list in `log.md` and in the final summary, and take approvals from the user in chat.
