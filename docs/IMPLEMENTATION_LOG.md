# Implementation log

## Phase 1: local foundation

The user selected MongoDB instead of the initially suggested PostgreSQL. Work is split into meaningful batches, each committed and pushed before proceeding.

### Batch 1: Python API and MongoDB configuration

- Added FastAPI, PyMongo, environment-based configuration, and pinned direct dependencies.
- Added a MongoDB-aware health endpoint with HTTP 503 for database outages.
- Kept the API on loopback and left accounts and checklist routes for later phases.
- Found an existing MongoDB 8.2 Windows service running on `127.0.0.1:27017`; no Docker service or cloud resource is needed for this local setup.

Validation before the first push: Python source compilation passed, and a FastAPI test-client request returned HTTP 200 with `healthy`/`connected` against the existing local MongoDB service.

### Batch 2: React and API connectivity

- Added React, TypeScript, and Vite with a loopback-only development server.
- Added a frontend connection check with loading, connected, database-offline, and API-offline states.
- Configured the Vite development proxy so the browser reaches the API through `/api`.
- Added Node.js 22 from conda-forge to the project environment definition; the defaults channel did not supply it.
- Kept account and checklist interactions out of the foundation screen until their implementation phases.

Validation before the second push: the TypeScript check and Vite production build passed. npm reported no known vulnerabilities during dependency installation. Added Vite's client type declarations to resolve the CSS side-effect import during the initial build.

### Batch 3: Local integration checks and run instructions

- Added integration checks that launch real API processes on isolated loopback ports.
- Verified the healthy MongoDB response and HTTP 503 for an intentionally unavailable database endpoint without stopping the shared MongoDB service.
- Wrote a uniquely identified temporary MongoDB record, stopped the test API process, started a new process, retrieved the same record, and removed only that record afterward.
- Added consolidated setup, startup, test, and shutdown instructions in `LOCAL_DEVELOPMENT.md`.
- Updated the root README to reflect MongoDB and the implemented local foundation.

Results on December 14, 2026:

| Check | Result |
| --- | --- |
| Backend Python compilation | Passed |
| TypeScript check and Vite production build | Passed |
| Real MongoDB health response | HTTP 200, healthy/connected |
| Unavailable MongoDB response | HTTP 503, degraded/disconnected; no connection details returned |
| Temporary record across API process restart | Passed; temporary record removed afterward |
| Backend integration suite | 3 tests passed |
| Frontend development proxy to API and MongoDB | HTTP 200, healthy/connected |
| Frontend HTML served | HTTP 200 with BeforeSubmit title |

The local backend and frontend were started on ports 8000 and 5173 for verification. Automated browser access was unavailable, so visual layout and clicking the connection retry control have not been verified in a browser. Those remain manual checks, not reported passes.

Phase 1 does not implement user accounts, saved checklists, model inference, or AWS deployment. The temporary-record check proves the MongoDB storage foundation across an API restart, not the later authenticated saved-work workflow.

## Phase 2: accounts and access

### Batch 1: server-side accounts and sessions

- Added the one-time interactive administrator setup command with Argon2 password hashing.
- Added unique indexes for normalized usernames and the single administrator, plus expiration indexes for sessions and login-attempt windows.
- Added login, session lookup, logout, and administrator-only regular-user listing, creation, and deletion.
- Added hashed opaque session tokens in HttpOnly, SameSite=Strict cookies, CSRF checks, origin checks, and a basic failed-login limit.
- Checked session expiry and account existence on every protected request; account deletion also removes its sessions.
- Added integration tests against disposable MongoDB databases and real API processes.

The first full run passed 11 tests (8 account tests and 3 foundation tests). Tests cover the one-time command, password hashing, regular-user restrictions, role injection, duplicate usernames, logout token replay, expiry, restart persistence, CSRF/origin enforcement, login limiting, and deletion revocation. The disposable databases are removed after each test. No real administrator password has been created or committed.

### Batch 2: sign-in and account management screens

- Replaced the promotional foundation screen with a plain sign-in form and a compact signed-in workspace.
- Added an administrator-only Users view with account creation, a user list, and explicit deletion confirmation.
- Added logout and session restoration without storing passwords or session credentials in browser storage.
- Recheck account access on focus, visibility changes, and a 30-second visible-tab interval; an expired or deleted session returns to sign-in.
- Added five component interaction tests for the account workflow. All five passed, and TypeScript plus the production build passed.

Visual browser verification and consolidated Phase 2 documentation follow in the final batch. Component tests are not reported as a real-browser visual review.

### Batch 3: final access checks and documentation

- Added a regression check so a delayed session lookup cannot restore the workspace after logout.
- Prevented failed user-list loads from displaying a misleading empty list.
- Strengthened deletion verification with an intentionally restored orphaned session, and verified the single-admin unique index directly.
- Restarted the local API with the Phase 2 routes and confirmed anonymous session lookup through the frontend proxy returns HTTP 401.
- Recorded setup instructions, the manual two-session walkthrough, security behavior, and test evidence in `PHASE_2_VERIFICATION.md`.
- Final automated results: 12 backend integration tests, 6 frontend interaction tests, and the TypeScript/production build all passed.

Browser-tab automation remained unavailable, and the desktop screenshot did not match the selected browser window. This is recorded as a visual-verification limitation, not a passed browser test. The user must choose their own real administrator credentials with the interactive command; tests used only disposable accounts and databases.

### Manual verification follow-up

On December 14, 2026, the user confirmed initial administrator creation, administrator login, regular-account creation, and regular-user login. After being given the logout/refresh and deleted-account session/login checks, the user reported that the workflow worked well. Recorded this as user-reported browser verification in `PHASE_2_VERIFICATION.md`, without recording any usernames or passwords. Phase 2 is complete locally; Phase 3 remains the next implementation phase.

## Phase 3: checklist workflow

### Batch 1: persistent, owner-restricted checklists

- Added checklist creation, paginated listing, retrieval, editing, and deletion with owner-filtered database operations.
- Added item IDs, source-passage validation, content limits, timestamps, progress counts, and revision-based update protection.
- Reused authentication and CSRF checks; administrator status does not grant access to other users' work.
- Extended regular-account deletion to remove owned checklists.
- Added seven checklist integration tests using disposable databases, including real regular-user save/reopen and API-restart persistence.

All 19 backend integration tests passed. Checklist items are entered manually in this phase; no model extraction or simulated AI result is presented. The editor and user-facing workflow follow in the next batch.

### Batch 2: checklist screens and editing workflow

- Added personal checklist listing, pagination, and a new checklist form for pasted instructions.
- Added requirement/source editing, adding/removing items, save/cancel, source display, and confirmed deletion.
- Completion checkboxes save immediately; text edits use an explicit save button and dirty-state indicator.
- Added warnings before discarding unsaved work and a reload action for conflicting revisions.
- Added five checklist interaction tests and updated account tests for the live checklist workspace.

All 11 frontend interaction tests passed, along with TypeScript and the production build. The first checklist test needed a role-specific query to distinguish the requirement textbox from its identically named region; this was a test query correction. Running-route checks and consolidated Phase 3 verification follow in the next batch.

### Batch 3: final verification and local walkthrough

- Added owner-scoped pagination verification for 21 saved checklists across two pages.
- Added a frontend regression test confirming that cancelling logout preserves an unsaved checklist draft.
- Recorded current usage, source-validation behavior, revision conflicts, and a manual walkthrough in `PHASE_3_VERIFICATION.md`.
- Updated the README and local development instructions to reflect the implemented checklist workflow and the remaining manual extraction boundary.
- Final results: 20 backend integration tests, 12 frontend interaction tests, and TypeScript/production build passed.
- The running API initially still served old routes despite its reload watcher. Restarted only the identified project process and its Python children, then verified the new checklist routes were registered, anonymous GET/POST through the React proxy returned HTTP 401, and MongoDB health returned HTTP 200.

The API is running locally with the new routes. Tests used disposable databases; the running-route checks did not create or read real user checklists. User browser verification of Phase 3 remains pending. No model extraction, vLLM, or AWS resources were added.

## Phase 4: real local AI integration

The user asked to proceed while Phase 3's manual browser verification remains pending.

### Batch 1: local model configuration and validated client

- Found an NVIDIA RTX 5070 Laptop GPU with 8,151 MiB VRAM, approximately 32 GiB system RAM, and an installed Docker Desktop Linux/WSL2 engine.
- Started Docker Desktop and began downloading the official vLLM v0.13.0 image; selected public Qwen3-1.7B for the initial local test.
- Added loopback-only Docker Compose configuration, cache volumes, conservative single-sequence settings, and local start/stop documentation.
- Added a real HTTP client for vLLM's OpenAI-compatible structured-output API, quotation validation, failure handling, deduplication, and prompt-free request metrics.
- Moved httpx into runtime dependencies and added model settings with secret placeholders.

Five model-client tests passed using explicit HTTP fixtures for error and validation checks. Docker Compose configuration validation passed. These fixture tests are not real-inference evidence; actual model startup and end-to-end generation remain to be verified after the download.

### Batch 2: authenticated generation and review

- Added a session/CSRF-protected generation route with one active model request per API process.
- Validate the schema, model identity, completion status, and source passages before storing any result. Recheck the session after generation so logout, expiry, or deletion while waiting prevents saving the output.
- Preserve model name, request ID, round-trip elapsed time, and token counts with a generated checklist; do not log user instructions or generated content.
- Added Generate checklist and Create manually actions. Generated items open in the editor for review; failures retain the pasted input.
- Fixed creation timestamp precision to match MongoDB's millisecond storage after a create/reopen comparison exposed the mismatch.
- Added four API generation tests with an explicitly simulated local HTTP endpoint, two frontend generation tests, and an opt-in test for actual vLLM inference plus restart persistence.

Four generation route tests and all 14 frontend interaction tests passed; TypeScript and the production build passed. Real inference is still pending the container/model startup and is not inferred from fixture tests.

### Model quality checks and revision

- The initial Qwen3-1.7B server completed the full real authenticated workflow on a three-requirement synthetic example, measured at 4,716 ms for 173 prompt tokens and 84 completion tokens. The evidence is retained as `INITIAL_MODEL_TRIAL.json`, not presented as the final model's performance.
- Broader tests exposed unsupported quotations and empty output from the smaller model. Tightened source boundaries and switched to the official instruction-tuned Qwen3-4B-Instruct-2507-FP8 model, pinned to revision `8591804019c8b22094c3b5b4454e0edc05dffc98`.
- Verified that the FP8 model starts successfully on the available GPU. Its short passages and actions are schema-limited to 240 characters.
- Unsupported suggestions are excluded rather than saved as quotations. Their count is preserved and shown to the user, with a reminder to check for missing requirements. If none survive validation, the request fails and nothing is saved.
- Added regression checks for mixed supported/unsupported output and the visible omission warning. Final real-model and full-workflow verification follow below.

The revised longer-input check produced 30 candidates from the 9,116-character course brief. Twenty-three passed quotation validation and seven were excluded. The process completed successfully without saving the diagnostic result into a real user's account. This is evidence of a usable supported draft, not proof of complete coverage.

## Full local verification

Ran `scripts/verify-local.ps1` with actual model inference enabled. All 31 backend tests, 15 frontend interaction tests, TypeScript/production build, running application checks, and Git whitespace validation passed. The real-model test exercised generation, save/update, logout denial, process-restart retrieval, denied regular-user account management, cross-user ownership, and deleted-account session/login revocation.

The final warm-server model request measured 2,258 ms for 260 prompt tokens and 74 completion tokens, producing three supported items with no exclusions. Saved exact context and limitations in `LOCAL_MODEL_MEASUREMENT.json`; retained the initial 1.7B trial separately. Added `ARCHITECTURE.md`, a repeatable verification script, and `LOCAL_VERIFICATION.md` with the user's browser walkthrough. Tests used disposable databases and did not change the user's existing accounts or saved work. User browser testing of the new checklist/model flow remains pending.

### Shutdown

At the user's request, stopped the project FastAPI server, Vite frontend, and local vLLM container after verification. Retained MongoDB, saved application data, and downloaded model caches for later use. Restart commands remain in `LOCAL_DEVELOPMENT.md` and `deployment/LOCAL_MODEL.md`.

## AWS CLI preparation - December 15, 2026

The user selected AWS CLI so project infrastructure can be removed after exams/review. They clarified that they will explicitly tell us when deletion is appropriate; no automatic schedule or deadline is authorized.

Installed the official current-user AWS CLI v2.44.0 after verifying the Amazon installer signature. No profiles were configured, no credentials were displayed, and no AWS resources were created or deleted. Added a read-only profile/identity helper and `deployment/AWS_CLI_AND_CLEANUP.md`. The planned deployment will track a project-specific CloudFormation stack and owned resource inventory, with account/region checks and leftover-resource verification before claiming teardown is complete. Cloud architecture, hardware/free-tier feasibility, and actual teardown implementation remain pending authenticated account access and provisioning.

### Dedicated IAM credentials

The first browser login selected a broader assumed role. At the user's request, cleared that profile's local cached sign-in and verified it no longer authenticated. The user then supplied an IAM key CSV for the dedicated deployment user.

Excluded exported key CSVs from Git, verified the supplied file was untracked, moved it outside the project into the user's AWS imports folder, and configured `beforesubmit-iam` through the local CLI without displaying key values. STS verified the intended `beforesubmit-deployer` IAM user. Updated the read-only helper's default profile and deployment notes. No cloud resources or IAM permissions were changed. Deployment permissions and hardware/free-tier feasibility remain to be established.

## Remote MongoDB connection - December 15, 2026

The user supplied `mongo_online` in `.env.example` and requested a connection test and replacement of the local connection. Moved the URI into ignored `backend/.env` as the supported `MONGODB_URI` setting and removed the real value from the tracked example without displaying it. Corrected reserved-character encoding in the URI credentials, then verified ping, application index creation, and one uniquely identified temporary write/read/delete probe. No existing remote data was deleted or local account/checklist data migrated. The remote application database had no administrator.

Restarted the project API to load the remote settings. Kept the existing local MongoDB service and data. Updated the verification script to force disposable database fixtures to localhost so future local regression runs do not create/drop test databases on the remote cluster. AWS/private-network compliance and any remote provider lifecycle remain separate deployment checks.

Verification: remote-backed running-app health passed. `verify-local.ps1 -SkipLiveModel` passed 30 backend tests (one real-model test explicitly skipped), all 15 frontend tests, and the production build. The private `.env` is ignored/untracked; the public example contains only local defaults and a remote URI placeholder. No credentials were displayed or staged.

### Administrator migration and prior architecture review

At the user's explicit request, copied only the local administrator record to the online application database. Checked that there was exactly one local administrator, no remote administrator, and no username collision before insertion. Preserved the account ID, username, Argon2id password hash, administrator role, and creation time. Verified matching identity/hash and exactly one remote admin afterward. The source local account remained intact; remote regular-user, session, and checklist counts were unchanged. No password or hash was displayed or written to repository files.

Read the six-page prior Gitea deployment report and visually reviewed its architecture/VPC/instance evidence. Recorded a three-instance adaptation for React/Nginx, private FastAPI/MongoDB, and private vLLM in `docs/AWS_ARCHITECTURE_REVIEW.md`, including cost, hardware, privacy, and account-boundary limitations. A read-only EC2 hardware lookup with the dedicated IAM profile was denied for missing `ec2:DescribeInstanceTypes`; prepared a narrow read-only discovery policy as a reviewable artifact, without applying it or provisioning resources.

## AWS deployment and verification - December 15, 2026

Confirmed the simplified AWS project's assigned region is Ohio (`us-east-2`); the initial Northern Virginia request hit an organization denial. Correcting the discovery policy/CLI region resolved hardware discovery without modifying organization policies or activating advanced features. The owner created/attached the customer-managed deployment policy after correcting inline-size and ARN-variable format issues. Added tagged-VPC authorization for child networking resources. Cleaned the initial failed stack, VPC and unused imported key before retrying; no application instances had launched in that attempt.

Deployed the three-instance `beforesubmit-final` CloudFormation stack. Public t3.small serves compiled React/Nginx HTTPS and private outbound traffic. Private t3.small runs FastAPI/MongoDB; private m7i-flex.large runs CPU vLLM. Root disks are encrypted and delete on termination. Imported only the SSH public key through CLI and recorded its native ID outside Git, avoiding CloudFormation's SSM cleanup dependency. Fixed Windows ProxyJump handling of paths containing spaces. Migrated the same administrator over SSH input and verified the original hash/identity; did not copy development sessions, regular users or checklists.

Pinned CPU vLLM 0.21.0; corrected its release-specific no-request-logging option. The 1.5B trial paged heavily during initialization on 8 GiB, so the accepted cloud deployment uses pinned Qwen3-0.6B with BF16, explicit CPU binding and 1 GiB KV cache. The local GPU model remains separate. Obtained a valid Let's Encrypt certificate for `https://beforesubmit.3.16.203.8.sslip.io`.

All 25 deployed HTTPS workflow checks passed: actual generation, regular-user login, administrator operations, secure cookies, owner isolation including admin access denial, editing/check-off, persistence through API/MongoDB restart, logout, deletion revocation and private-network boundaries. Removed disposable users and the operator-seeded verification session. Admin password login remains the student's browser walkthrough; no password was requested by the automated verifier.

First synthetic generation: 27,204 ms model latency, 265 prompt/86 completion tokens, three supported requirements, zero exclusions. Warm repeat: 19,346 ms, 273 prompt/86 completion tokens, all three expected actions and exact quotations. Saved credential-free public records in `AWS_WORKFLOW_MEASUREMENT.json` and `AWS_MODEL_MEASUREMENT.json`; private stack/resource/key inventory remains ignored. Production build and 15 frontend tests passed. Added report evidence, a five-minute video outline and account/stack-checked cleanup with leftover verification. The accepted stack remains running until the user explicitly requests deletion after marking.

## Final submission report - December 15, 2026

Re-read all four pages of the assignment brief before drafting the report. Expanded cloud verification to 33 checks, including a denied regular-user account-creation POST with confirmation that no account was created, a generation request rejected after logout, fresh login/retrieval after API/MongoDB restart, and rejection of deleted credentials. The actual first-admin CLI passed four checks on the AWS app host using a fresh uniquely named disposable database, then removed only that database; the production admin remained unchanged. Final acceptance generation took 18,825 ms, with 271 prompt/86 completion tokens and three supported items. Published separate final evidence records without credentials.

Created a seven-page final report in editable DOCX and PDF with the product proposal, actual architecture diagram, access/persistence design, deployment and shutdown commands, verification table, three cloud measurements, evidence-based CPU model choice, inferred 20-request admission behavior, limitations, references and AI-use disclosure. Native background Word export stalled and was stopped; the final PDF was rendered directly from the same DOCX paragraphs, tables, embedded diagram and links. Inspected every PDF page and corrected the diagram/spacing; the PDF is the layout-checked submission artifact and Word remains an editable copy whose pagination can vary. No video link or unperformed manual administrator password-login test was invented.

## Longer demo quotation fix - December 15, 2026

The user reported unmatched quotations on the AWS website. Reproduced the failure with a synthetic longer assignment: the small model used the internal BEGIN_ASSIGNMENT marker as every source. Tested constrained source strings, then source-first generation; although the strings matched input, manual review found mismatched action/citation pairs and unsupported explanatory wording. Kept these intermediate trials only in ignored tmp storage.

Simplified the accepted model contract to selecting integer IDs of numbered original passages. The model still identifies requirements; the backend validates IDs and uses selected original text for both editable actions and quotations. Removed synthetic boundary markers from the prompt, bounded candidate passage count/length, retained all input in the fragmented-input fallback, enforced strict IDs, deduplicated selections and retained independent passage validation. No fabricated fallback checklist was introduced, and failures still surface normally.

Deployed only the updated API client and restarted its service without changing accounts or existing saved work. Both exact longer demo inputs, including Unicode dash/apostrophe characters, passed regular-user HTTPS generation and retrieval: nine items each; 10,813 ms and 10,718 ms; zero exclusions. Manual inspection confirmed original wording for the word count, introduction, comparison, chart, citations, recommendation, title page, PDF deadline and filename, and the website pages/navigation/accessibility/repository/README/video/submission requirements. Saved credential-free evidence in AWS_DEMO_REGRESSION.json and removed the disposable user's sessions/checklists/account. Backend suite: 32 passed, one local GPU live test explicitly skipped; two actual cloud model cases verified separately. The earlier report measurements remain historical baseline observations of the prior prompt protocol.
