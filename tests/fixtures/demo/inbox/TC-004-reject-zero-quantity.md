# TC-004 Adding an item with quantity 0 is rejected

**Application:** Demo App · **Priority:** Medium · **Type:** Functional, UI (negative)

> Not automated yet - this is the onboarding exercise: run `/convert-testcase TC-004-reject-zero-quantity.md local`
> in Claude Code or Copilot Chat and review what the agent chain produces.

## Preconditions
- User is signed in.

## Steps
| # | Action | Expected result |
|---|--------|-----------------|
| 1 | Open the Dashboard | The "Dashboard" heading is shown |
| 2 | Enter item name "Zero quantity check" and quantity 0, click "Add item" | The browser blocks submission or the notice "quantity must be a positive integer" is shown |
| 3 | Look at the Items table | "Zero quantity check" is not listed |
