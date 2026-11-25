---
id: ui-login-session
type: pattern
name: Reuse the logged-in session
aliases: []
tags: []
status: active
links: []
use_when: [login, sign in, session, storage state, auth setup, sso, mfa]
---
- 2026-11-03 [pattern] Log in once per run in the auth-setup project and reuse the saved session; a spec that tests login itself opts out with test.use({ storageState: { cookies: [], origins: [] } }) - see tests/ui/login.spec.ts
