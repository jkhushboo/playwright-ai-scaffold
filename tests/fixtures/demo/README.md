Frozen copies of the demo project's config, OpenAPI spec and manual test cases.
The framework self-tests (tests/meta) use these instead of config/project.json,
demo-app/ and testcases/inbox/, so they keep passing after a client project is
configured and the demo app is removed. Do not edit to match a client.
