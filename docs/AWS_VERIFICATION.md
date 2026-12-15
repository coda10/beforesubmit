# AWS verification - December 15, 2026

**Live application:** https://beforesubmit.3.16.203.8.sslip.io

The deployed HTTPS workflow passed **33 checks** using actual private AWS MongoDB and CPU vLLM. Four additional setup checks exercised the actual administrator CLI in a fresh disposable cloud database. The user's administrator password-login/browser walkthrough remains to be completed. Automated verification used an operator-seeded ten-minute administrator session over SSH, then removed it; regular users logged in with passwords over HTTPS.

## Deployed architecture

| Component | Instance | Boundary |
| --- | --- | --- |
| Compiled React, Nginx HTTPS and private-subnet outbound relay | t3.small, 2 vCPUs / 2 GiB | One public IPv4; restricted operator SSH |
| FastAPI and MongoDB 8.0 | t3.small, 2 vCPUs / 2 GiB | No public IP; API only from proxy; database on loopback |
| vLLM 0.21.0 and Qwen3-0.6B | m7i-flex.large, 2 vCPUs / 8 GiB | No public IP; model only from application security group |

Ubuntu 24.04, required IMDSv2, and encrypted root volumes are used. The 68 GiB of root storage deletes on termination. No managed NAT Gateway, load balancer, S3 bucket, IAM role or managed database was created. Local and online development databases remain separate and intact.

The administrator account ID, username, Argon2id hash, role and creation time were copied to private AWS MongoDB over SSH input and verified without displaying/saving the hash. Development users, sessions and checklists were not copied.

## Actual verification results

| Area | Result |
| --- | --- |
| HTTPS and health | Frontend HTTP 200; private MongoDB connected |
| Authentication | Anonymous checklist requests denied; both disposable users logged in |
| Cookies | Secure, HttpOnly and SameSite=strict verified |
| Permissions | Admin creates/deletes users; regular user management denied |
| AI | Actual cloud model generated a stored checklist with supported quotations |
| Ownership | Second user cannot read/edit/delete another user's checklist; admin cannot read it either |
| Workflow | Owner edits and checks off a requirement |
| Persistence | Edited text, completion and session survive API and MongoDB restart |
| Revocation | Logout denies access; deleting an active user revokes the existing session |
| Network | App/model have no public IP; public proxy ports 27017, 8000 and 8001 inaccessible |
| Cleanup | Disposable users and temporary verification session removed |

Final evidence: [AWS_SUBMISSION_VERIFICATION.json](AWS_SUBMISSION_VERIFICATION.json) and [AWS_ADMIN_SETUP_VERIFICATION.json](AWS_ADMIN_SETUP_VERIFICATION.json). The initial 25-check record remains in [AWS_WORKFLOW_MEASUREMENT.json](AWS_WORKFLOW_MEASUREMENT.json). Verification implementations: `deployment/verify_aws.py` and `deployment/verify_admin_setup.py`. The expanded run verifies a denied account-creation POST with no new account, generation denied after logout, fresh sign-in/retrieval after restart, and fresh login rejected after deletion. Public evidence contains no account IDs, private keys, database URIs or session tokens.

## Model quality and latency

The final model is **Qwen/Qwen3-0.6B**, revision `c1899de289a04d12100db370d81485cdf75e47ca`, running through the official pinned CPU vLLM 0.21.0 image. BF16, one sequence, an 8,192-token context and a 1 GiB KV cache are configured. The initial 1.5B trial caused heavy swap pressure during startup on the 8 GiB instance and was replaced before acceptance testing. Cloud results do not use the development computer's GPU model.

Synthetic input:

> Submit a PDF report. Include an architecture diagram. Record a five-minute demonstration video.

| Request | Model latency | Prompt tokens | Completion tokens | Supported requirements | Excluded quotes |
| --- | --- | --- | --- | --- | --- |
| First deployed HTTPS workflow request | 27,204 ms | 265 | 86 | 3 | 0 |
| Second warm request from private application client | 19,346 ms | 273 | 86 | 3 | 0 |
| Final expanded acceptance workflow | 18,825 ms | 271 | 86 | 3 | 0 |

The first end-to-end HTTPS request took 27,265 ms. The second request's exact actions and source quotations are recorded in [AWS_MODEL_MEASUREMENT.json](AWS_MODEL_MEASUREMENT.json); all three explicit requirements were recovered. Randomized source markers explain the different prompt-token counts.

These short requests are not a general benchmark. Long inputs can be slower, omit requirements or exceed the 1,536-token output budget. Matching quotations do not prove correct interpretation or complete coverage. Users must review/edit suggestions; manual creation remains available. CPU generation allows up to 300 seconds, with matching frontend/proxy timeouts.

## Operational state

- Running for review; there is no scheduled deletion. Free-tier eligibility does not guarantee zero charges for instances, disks, IPv4 or transfer.
- Immutable stack ARN, resource inventory, imported public-key ID and SSH private state are recorded only under ignored `deployment/state/`.
- One failed initial stack was cleaned up before the successful retry. The final model runtime was corrected through `install-model.sh`; repository bootstrap configuration now matches it. No organization policy was modified or advanced features activated.
- The public hostname uses external sslip.io DNS and the current public IP. Avoid stopping/starting the proxy during marking: a changed IP requires reconfiguring HTTPS and sharing the new URL. Ordinary OS reboot retains the address.
- Sign in with your existing administrator password and follow [VIDEO_WALKTHROUGH.md](VIDEO_WALKTHROUGH.md).
- [Deployment and cleanup commands](../deployment/AWS_DEPLOYMENT.md) delete only recorded assignment resources after the user explicitly requests it. Teardown has not been executed against the accepted deployment.
