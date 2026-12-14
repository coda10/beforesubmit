# Phase 2: accounts and access

Verified locally on December 14, 2026. No AWS deployment or model requests are involved.

## Implemented behavior

- A one-time interactive setup command creates the sole administrator with an Argon2id password hash.
- Regular users sign in with a username and password; there is no self-registration or email requirement.
- Only the administrator can list, create, or delete regular accounts.
- Session tokens are random, sent in HttpOnly cookies, and stored only as hashes in MongoDB.
- Protected requests check session expiry and current account existence. Logout removes the session. Deletion removes the account and its sessions; even an orphaned session cannot access a deleted account.
- Usernames are normalized to lowercase and uniquely indexed. The administrator role has its own partial unique index.
- Authenticated mutations require a session-specific CSRF token. All mutation requests require a custom header and pass origin checks.
- The frontend restores sessions and rechecks them on focus, visibility changes, and every 30 seconds while visible and signed in. Server-side revocation applies immediately to the next protected request; the idle screen may remain visible until a recheck.

## Recorded automated results

| Check | Evidence | Result |
| --- | --- | --- |
| Initial administrator setup | Stored password verifies against an Argon2id hash; rerun exits without prompting or adding an account | Passed |
| Single administrator | Direct insertion of a second admin is rejected by MongoDB's unique index | Passed |
| Administrator creates regular user | Real API returns HTTP 201; response contains no password field | Passed |
| Regular-user restrictions | Direct create/list/delete requests return HTTP 403; attempted extra account is absent from MongoDB | Passed |
| Role injection | Account-creation payload with `role: admin` is rejected, HTTP 422 | Passed |
| Duplicate usernames | Case-equivalent username rejected, HTTP 409 | Passed |
| Logout | Session removed server-side; replayed old token returns HTTP 401 | Passed |
| Expiry | Expired session rejected before asynchronous TTL cleanup | Passed |
| API restart | Existing unexpired session works after a new API process starts | Passed |
| Deletion | Existing session and fresh credentials fail; restoring an orphaned session still returns HTTP 401 | Passed |
| Administrator protection | Regular-account deletion route cannot delete the administrator | Passed |
| CSRF/origin protection | Wrong CSRF token, unapproved origin, and missing custom mutation header rejected | Passed |
| Login failures | Generic authentication error and failed-attempt limit verified | Passed |
| Frontend interaction tests | Login, wrong credentials, regular-user controls, logout, admin creation/deletion confirmation, deleted-session handling, delayed-session-check race | 6 tests passed |
| Backend integration suite | 9 account tests plus 3 foundation tests, with real MongoDB and isolated API processes | 12 tests passed |
| TypeScript and production build | `npm --prefix frontend run build` | Passed |
| Running development proxy | Anonymous `/api/auth/me` through port 5173 returns HTTP 401; `/api/health` returns HTTP 200 | Passed |

Account tests generate passwords in memory and use disposable `beforesubmit_test_<random-id>` databases. These are removed after each test. No production/local-user credentials are written into source files or test logs.

Direct browser-tab automation was unavailable. A desktop preview exposed the sign-in screen, but the returned screenshot did not match the selected browser window, so it is not treated as a full visual or end-to-end browser verification. Component interaction tests and real API integration tests passed. The user subsequently performed browser checks and reported success, as recorded below.

## User-reported browser results

On December 14, 2026, the user confirmed creating the administrator, signing in, creating a regular user, and signing in as that user. After receiving the follow-up access-check sequence, the user reported that it worked well:

- The regular account has no Users control.
- Signing out and refreshing requires signing in again.
- Deleting the test user as administrator ends access through the existing regular-user session.
- A fresh login using the deleted credentials fails.

These results are user-reported manual verification, separate from the automated tests above. No account names or credentials are recorded here. The complete walkthrough below is retained for future retesting.

## Manual two-session walkthrough

1. Run MongoDB, the Python API on `127.0.0.1:8000`, and Vite on `127.0.0.1:5173` as described in `LOCAL_DEVELOPMENT.md`.
2. From the repository root in the activated environment, run:

   ```powershell
   Push-Location backend
   python -m app.cli create-admin
   Pop-Location
   ```

3. Choose the admin username/password at the prompts. Running the command again should report that an administrator already exists without changing it.
4. Sign in at `http://127.0.0.1:5173`. Open **Users** and create a disposable regular account with a password of at least 10 characters.
5. In a private window or separate browser profile, sign in as the regular user. It should show the Checklists workspace with no Users control.
6. Sign out and verify refreshing still shows Sign in. Sign back in as the regular user.
7. As the administrator, delete that disposable regular user and confirm the deletion.
8. Return to the regular user's window. Focusing the window, refreshing, or its periodic session check should return it to Sign in. A fresh login with the deleted credentials should fail.
9. Sign out as administrator and sign back in to verify the account still works.

The backend tests provide the direct-request proof that regular users cannot manage accounts; hiding controls alone is not the access-control evidence.

## Boundaries

Checklist generation, checklist ownership, saved user results, and model access are not yet implemented. Their protected routes must reuse the current session dependency in later phases. Do not report the full course workflow as complete based on Phase 2.

Local HTTP uses `COOKIE_SECURE=false`. The later HTTPS deployment must enable secure cookies and set the permitted origin list for its actual address. The current username/client-address login limit is a local safeguard; reverse-proxy identity handling and broader abuse controls remain deployment work.
