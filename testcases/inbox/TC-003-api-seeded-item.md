# TC-003 Item created through the API is shown on the dashboard

**Type:** Functional, API + UI

| # | Action | Expected result |
|---|--------|-----------------|
| 1 | Create an item through the API (POST /api/items) | 201 Created with the item |
| 2 | Open the Dashboard | The item is listed in the Items table |
| 3 | Delete the item through the API | 204 No Content |
