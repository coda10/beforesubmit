# Five-minute demonstration outline

Use the actual verified AWS URL from `deployment/state/inventory.json` once deployment passes. Do not record AWS credentials, the private `.env`, browser password-manager dialogs, or administrator passwords. The cloud deployment is not verified merely because the scripts exist.

| Time | Show | Explain |
| --- | --- | --- |
| 0:00–0:30 | Application login page and purpose | BeforeSubmit turns pasted assignment instructions into an editable checklist with supporting quotations. |
| 0:30–1:15 | Administrator login and account creation | Only the administrator can create/delete accounts. Use a disposable demonstration user. |
| 1:15–2:30 | Sign in as the user; paste a short assignment; generate | The Python backend calls the project's actual AWS-hosted open-weight model through vLLM. Show the measured response time from the verification record if available. |
| 2:30–3:15 | Review a requirement and its supporting passage; edit/save/check off | Suggestions must have quotations supported by the pasted instructions. The user reviews the model's work. |
| 3:15–3:45 | Reload, reopen the checklist, log out/in | MongoDB preserves progress; server-side sessions control access. |
| 3:45–4:20 | Architecture diagram and private AWS instances | Public HTTPS proxy; private API/MongoDB; private vLLM. Database/model ports are not public. |
| 4:20–4:45 | Administrator deletes the demo user; old user session fails | Account deletion revokes existing sessions and removes that user's stored checklists. |
| 4:45–5:00 | Git history and limitations | Show incremental development; explain smaller CPU model and manual review. Resources are removed after marking when requested. |

Short demonstration instructions:

> Submit a PDF report. Include an architecture diagram. Record a five-minute demonstration video.

Generate once before recording to verify model readiness. Do not pre-claim that every requirement will be extracted. If generation fails, fix the integration before recording an AI demonstration; manual entry is a separate supported feature.

Report evidence should distinguish automated cloud verification, local tests, and your own browser walkthrough. The cloud verifier deliberately uses a temporary administrator session seeded by the operator; your recording supplies the actual administrator password-login walkthrough.
