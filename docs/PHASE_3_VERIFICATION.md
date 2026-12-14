# Phase 3: checklist workflow

Local implementation on December 14, 2026. This phase covers manual checklist preparation, editing, ownership, and persistence. It does not perform AI extraction or use a simulated model response.

## Behavior

1. A signed-in user pastes assignment instructions and supplies a title.
2. Creating the checklist saves an empty draft owned by that user.
3. The user adds requirements and copies supporting passages from the instructions.
4. The user saves edits, then checks requirements off as work is completed.
5. Completion checkboxes save immediately; text edits require an explicit save.
6. The user can sign out, return, and reopen the same checklist with its saved progress.

The server filters every checklist operation by the authenticated owner. Administrators have no override. Foreign and nonexistent IDs both return HTTP 404. Ownership fields cannot be supplied or changed by the client. Deleting an account removes its owned checklists in the normal deletion flow and blocks its existing sessions.

Supporting passages must occur in the instructions, with whitespace differences allowed. This verifies that a quote exists; it does not establish that the requirement accurately interprets it. Content limits and unique item IDs are validated before saving. Revision checks prevent an older tab from silently overwriting a newer version.

## Verification

Backend tests use real local MongoDB and API processes with disposable databases. Frontend tests use component interactions with simulated HTTP responses; they are not a full browser test.

| Check | Result |
| --- | --- |
| Create, edit, check off, sign out/in, reopen | Passed in backend and frontend tests |
| Foreign-user and administrator access to another user's work | Read, list, update, and delete denied |
| Client-supplied ownership fields | Rejected |
| Anonymous access and missing CSRF authorization | Denied |
| Invalid supporting quote, blank/oversized instructions, duplicate item IDs | Rejected without overwriting saved content |
| Source whitespace differences from pasted text | Accepted |
| Stale revision | HTTP 409; newer saved progress preserved |
| Regular-user checklist after a real API process restart | Content, passages, and completion state preserved |
| Deleted account accessing saved work | Existing session and fresh login denied; owned records removed |
| Paginated listing | 21 records retrieved across two pages with owner isolation |
| Unsaved navigation and logout cancellation | Draft retained when discard is cancelled |
| Rejected save and revision conflict in editor | Draft retained; explicit reload offered for conflict |
| Checklist deletion | Explicit confirmation required in interface |
| Backend integration suite | 20 tests passed (8 checklist, 9 account, 3 foundation) |
| Frontend interaction suite | 12 tests passed |
| TypeScript and production build | Passed |
| Running React proxy to checklist GET/POST without a session | HTTP 401 for both; no checklist created |
| Running API checklist routes and MongoDB health | Routes registered; health HTTP 200 |

The running development API initially still served the previous routes despite its reload watcher. It was restarted explicitly and the running-route checks above then passed. Manual browser verification by the user is pending; no new browser result is claimed here.

## Manual walkthrough

1. Open `http://127.0.0.1:5173` with the local API and MongoDB running. Sign in as a regular user.
2. Choose **New checklist**, enter a title, and paste:

   ```text
   Submit a report as a PDF.
   Include three references.
   Add a short conclusion.
   ```

3. Choose **Create checklist**, then **Add requirement**. Enter `Submit the report as a PDF` with the supporting passage `Submit a report as a PDF.`
4. Add another requirement with the passage `Include three references.` and save the checklist.
5. Check the first requirement off and wait for **Saved.** Return to the list, reopen the checklist, and confirm one of two items is complete.
6. Edit a requirement or supporting passage, save, and reopen it to confirm the edit remains. An invented passage should show an error and leave the unsaved draft available for correction.
7. Sign out, sign in again, and reopen the saved checklist.
8. Stop and restart only the project's Python API. Sign back in if needed and confirm the same saved content and completion status remain.
9. In a separate session as another regular user, confirm the checklist is absent. Direct guessed-ID access is covered by the automated backend tests.
10. Optional: open the same checklist in two tabs, save an edit in the first, then try saving an older version in the second. The second should report a conflict and offer **Reload saved version**.

Use only disposable users/checklists for deletion checks. No usernames, passwords, or user-provided instructions are recorded in this verification document.
