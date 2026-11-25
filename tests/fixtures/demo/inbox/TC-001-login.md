# TC-001 Login with valid and invalid credentials

**Application:** Demo App · **Priority:** High · **Type:** Functional, UI

## Preconditions
- A registered user exists (credentials from the environment).

## Steps
| # | Action | Expected result |
|---|--------|-----------------|
| 1 | Open the login page | Username and Password fields and a "Sign In" button are shown |
| 2 | Enter the valid username and password, click "Sign In" | The application shell with its main navigation is shown |
| 3 | Sign out, open the login page again, enter username "invalid-user" and password "invalid-password", click "Sign In" | The error "Invalid username or password" is shown, user stays on the login page |
