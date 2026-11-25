# TC00001 Valid OrangeHRM login opens PIM > Add Employee screen

**Application:** OrangeHRM · **Priority:** P1 · **Type:** Functional, UI · **Category:** Positive

## Preconditions
- OrangeHRM is deployed and accessible in the test environment.
- A Test User account exists with the HR Administrator role and permission to access PIM.
- The account has valid synthetic credentials supplied through `APP_USERNAME` and `APP_PASSWORD` for this run.
- PIM is available and displays the Add Employee option after authentication.

## Test data
- Username: `${ENV:APP_USERNAME}`
- Password: `${ENV:APP_PASSWORD}`
- User role: HR Administrator

## Steps
| # | Action | Expected result |
|---|--------|-----------------|
| 1 | Navigate to the OrangeHRM application URL. | The login page is displayed. |
| 2 | Enter the configured username. | The Username field displays the entered username. |
| 3 | Enter the configured password. | The Password field contains the entered value and remains masked. |
| 4 | Click the Login button. | The application authenticates the user and displays the post-login landing page. |
| 5 | Click the PIM menu item. | The PIM section opens and its submenu is displayed. |
| 6 | Click the Add Employee submenu item. | The Add Employee page is displayed. |