# TC-002 Add an item from the dashboard

**Application:** Demo App · **Priority:** High · **Type:** Functional, UI + API

## Preconditions
- User is signed in.

## Steps
| # | Action | Expected result |
|---|--------|-----------------|
| 1 | Open the Dashboard | The "Dashboard" heading is shown |
| 2 | Enter a unique item name and quantity 2, click "Add item" | The notice "Added <name>" is shown |
| 3 | Look at the Items table | The new item is listed |
| 4 | (Back-end check) List items through the API | The new item is returned |
