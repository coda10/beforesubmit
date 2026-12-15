# Local verification

Completed automated verification on December 14, 2026. All services ran locally; nothing was deployed to AWS. The user's browser walkthrough for Phases 3 and 4 is still pending.

## Final results

The executed command was:

```powershell
.\scripts\verify-local.ps1
```

| Check | Observed result |
| --- | --- |
| Running frontend proxy, MongoDB health, authentication boundary, generation route | Passed |
| Backend suite | 31 tests passed, including the actual local vLLM test; no skips |
| Frontend interaction suite | 15 tests passed |
| TypeScript and production build | Passed |
| Git whitespace check | Passed |

Tests used randomly named disposable MongoDB databases and generated credentials held in memory. Those databases were removed afterward. The verification did not read or modify real users' saved work. Model failure tests use explicitly simulated HTTP responses; the live-model workflow below used the actual GPU server.

## Actual model workflow

The opt-in live test executed this sequence through real API processes and MongoDB:

1. Set up the test administrator and create a regular account as administrator.
2. Sign in as the regular user in a separate HTTP session.
3. Send pasted instructions through `/api/checklists/generate` to the real local vLLM `/v1/chat/completions` endpoint.
4. Validate the generated schema and every retained quotation. Save a completion update.
5. Log out. Verify both saved-result access and new generation now return HTTP 401.
6. Stop the test API process, start a new one, sign in again, and retrieve identical saved content, metadata, and completion progress.
7. Attempt regular-user account creation. Verify HTTP 403 and confirm no account was created.
8. Create a second regular user. Verify the first user's checklist is absent from its list and direct read/update/delete attempts return HTTP 404.
9. Delete the owner as administrator. Verify its existing session cannot retrieve the checklist, a new login fails, and its owned checklist records are removed.

The ordinary integration suite additionally checks the one-time admin command, single-admin index, password hashing, session replay after logout, expiry before TTL cleanup, role injection, CSRF/origin rules, concurrent-generation limits, session revocation while inference is pending, invalid output, timeout handling, ownership-field injection, revision conflicts, and pagination.

## Model measurement and request trace

The final model is **Qwen/Qwen3-4B-Instruct-2507-FP8**, served by **vLLM 0.13.0** on the RTX 5070 Laptop GPU (8,151 MiB VRAM). The Docker image digest and model revision are pinned in the Compose file.

The measured regular-user request used:

```text
Submit a report as a PDF. Include three references. Add a short conclusion.
```

Request ID `c0e796ee27d2441fb877bc51ee39a72b` reached the real model and returned three requirements with matching quotations, with no exclusions. The client measured **2,258 ms** from immediately before the non-streaming HTTP request to receipt of its complete response. vLLM reported **260 prompt tokens** and **74 completion tokens**. The server was warm from earlier checks, prefix caching was enabled, and requests ran one at a time. Downloads, model startup, browser rendering, quote validation, and MongoDB saving are outside this timing.

The generated draft was saved by the application, updated, and retrieved after its API process restarted. These assertions tie the inference result to the authenticated application workflow, rather than measuring a standalone canned response. See [the machine-readable measurement](LOCAL_MODEL_MEASUREMENT.json) and [architecture trace](ARCHITECTURE.md).

This is one latency observation, not an average, percentile, throughput benchmark, or prediction of AWS performance.

## Longer-input quality check and design decision

The initial 1.7B model passed a short example but produced unsupported quotations or empty output on broader inputs. Its first measurement is archived separately in [the initial model trial](INITIAL_MODEL_TRIAL.json); its timing is not directly comparable because the final measurement used different warm-up conditions and a changed prompt.

The larger instruction-tuned FP8 model fits the laptop while providing a better draft. On the 9,116-character course brief, the revised client retained **23 supported suggestions** out of **30 candidates** and excluded **7 unmatched quotations**. The application stores and displays the exclusion count. The source text contained PDF spacing, page-break, and line-wrap artifacts. We did not establish that all requirements were captured or that each action interpreted its quote correctly. The review/edit step and access to the original instructions remain part of the workflow.

The server validates short quotations and never presents unsupported suggestions as matched evidence. If no suggestions survive, the request fails without creating a checklist and the pasted input stays available for retry or manual entry.

The local deployment deliberately allows one active generation per application process and one vLLM sequence. Twenty simultaneous requests to this single-process prototype would admit one and reject the others with HTTP 429 while it is busy. This protects the laptop GPU and avoids an unbounded queue. The model service is the main compute constraint for expansion; changing the admission policy, benchmarking concurrency, and selecting suitable cloud hardware are later deployment work. This is the configured behavior, not a measured 20-user load test.

## Your browser walkthrough

Start the local services using `LOCAL_DEVELOPMENT.md`, then open `http://127.0.0.1:5173` and refresh to load the latest frontend. The project servers were stopped at the user's request after automated verification.

1. Sign in as administrator and create a disposable regular user. Use a private window or separate browser profile for that regular account.
2. Choose **New checklist**, enter a title, and paste the three-sentence example above. Choose **Generate checklist**.
3. Confirm the generated requirements and quotations appear in the editor. Edit one requirement, then choose **Save checklist**.
4. Expand a supporting passage and compare it with **Assignment instructions**. Check an item off and wait for **Saved.** Return to the list and reopen it.
5. Sign out, refresh, sign back in, and reopen the saved checklist. Its text and progress should remain.
6. To check a restart manually, stop and restart only the project Python API using the [local startup commands](LOCAL_DEVELOPMENT.md). Refresh and retrieve the checklist again. Do not stop a shared MongoDB service.
7. As another regular user, confirm the checklist is absent. The direct-request ownership checks are already covered by the automated suite.
8. As administrator, delete the disposable owner. Return to its window and refresh; it should require sign-in. The deleted credentials should fail.
9. Optionally stop only the model service and try generation: the error should preserve the input, and **Create manually** should still work. Restart the model service afterward and wait for healthy status.

Do not use a real account for deletion tests unless you intend to remove its saved checklists. No credentials are needed in this document or in chat.

## Repeat verification and stop services

The full script requires the frontend, API, MongoDB, and model to be running. `-SkipLiveModel` deliberately skips actual inference and is useful for ordinary regressions, but does not establish real-model integration.

Stop the model with:

```powershell
docker compose -f deployment/compose.local-model.yml stop
```

Use Ctrl+C in the project API/frontend terminals. Keep unrelated applications and the existing MongoDB service running if other projects use them. There are no AWS resources to shut down yet. [Model setup](../deployment/LOCAL_MODEL.md) explains cache retention and later startup.
