# BeforeSubmit AWS deployment

The project uses the assigned Ohio region (`us-east-2`). Deployment uses the dedicated `beforesubmit-iam` profile and the named CloudFormation stack `beforesubmit-final`. No GitHub Actions configuration or AWS key in the repository is required.

## Architecture

```mermaid
flowchart LR
 Browser -->|HTTPS| Proxy[Public Nginx / outbound relay]
 Proxy -->|private TCP 8000| API[Private FastAPI]
 API -->|localhost only| DB[(MongoDB persistent disk)]
 API -->|private TCP 8001| Model[Private CPU vLLM]
```

- Public proxy: `t3.small`, restricted SSH from the operator's current IPv4 only, public HTTP for certificate issuance/redirect and HTTPS for application use.
- Application: `t3.small`, no public IP; API access only from the proxy group; MongoDB bound to loopback, persistent on its encrypted root volume.
- Model: `m7i-flex.large`, 8 GiB RAM, no public IP; model access only from the app group. Official CPU vLLM image v0.21.0 is pinned by digest; `Qwen/Qwen3-0.6B` is pinned by revision.
- The public proxy forwards outbound traffic for the private subnet. No managed NAT Gateway, load balancer, bucket, IAM role, or managed database is created.
- Compiled React files are served by Nginx. Certbot obtains an HTTPS certificate for an IP-based `sslip.io` hostname. That DNS service is an external dependency and the public IP/hostname is not a secret.
- Existing admin account fields are copied over SSH input, preserving the password hash without asking for or saving the password. Existing development databases remain intact. Regular users, sessions, and checklists are not migrated.

Hardware being labeled free-tier eligible is not a zero-cost guarantee. Three instances, 68 GiB gp3 storage, a public IPv4 address, transfer, and possible CPU-credit usage must be checked against the actual account offer and credits. There is no automatic deletion date.

## Commands

Run with the `beforesubmit` Python environment from the repository root:

```powershell
python deployment/deploy.py prepare
python deployment/deploy.py launch
python deployment/deploy.py install
python deployment/verify_aws.py
python deployment/deploy.py status
```

The customer-managed IAM policy in `deployment/iam-deployment-policy.json` must first be created under IAM Policies and attached to the deployment user by the account owner. Its JSON exceeds the user inline-policy limit; do not paste it as a user inline policy. It grants regional infrastructure metadata access, creation of tagged assignment infrastructure, maintenance of tagged resources, and management of the named assignment stack. It does not grant IAM administration, unrelated database access, or access to application secrets. The tag-based boundary assumes other projects do not use `Project=beforesubmit`.

The `prepare` command compiles the frontend and builds allowlisted application bundles. It does not package `.env`, credentials, account exports, or source PDFs. State, SSH private keys, host keys, stack ARN, outputs, and detailed measurements stay under ignored `deployment/state/`.

The launch command imports only the public SSH key through the CLI, records its native key-pair ID, and records the immutable stack ARN as soon as AWS accepts creation. Importing the key outside CloudFormation avoids its unrelated SSM parameter-deletion permission check; no SSM access is granted. Cleanup removes the exact recorded assignment key after stack deletion. If a stack fails or rolls back, inspect `state/stack-events.json`; do not silently create duplicate infrastructure. Installation waits for bootstrap and actual model readiness. Do not call deployment complete until HTTPS and `verify_aws.py` pass.

Cloud verification uses disposable users. To avoid requesting the administrator password, the operator creates a ten-minute administrator session over SSH and removes it afterward. Regular-user password login, server-side administrator permissions, ownership, AI output, persistence through API/database restart, logout, and deletion revocation are exercised over HTTPS. The user's final browser walkthrough should include administrator password login.

## Cleanup after marking

Only after the user explicitly requests deletion:

```powershell
python deployment/deploy.py delete --confirm-delete
```

The script verifies the account and stack project tag, saves the resource inventory, deletes the immutable recorded stack ARN, waits for completion, and checks for remaining tagged instances, volumes, public addresses, snapshots and VPCs. All three root disks are configured to delete on termination, including assignment MongoDB/model caches. This deletes assignment data. It does not touch the existing local/online development databases or the user's other project.

After deletion starts, verify `DELETE_COMPLETE`, terminated instances, and no remaining project-tagged volumes, public addresses, snapshots, or chargeable resources. Record failures and remove only confirmed assignment leftovers. Revoke the dedicated key/policies separately through the account owner if needed; the deployment policy deliberately grants no IAM administration.
