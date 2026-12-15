# AWS architecture comparison

**Historical planning record.** The deployment described here has since been implemented and verified in Ohio using private AWS MongoDB, CPU Qwen3-0.6B and the public proxy as an outbound relay. Permissions were corrected without organization-policy changes. Use [AWS_VERIFICATION.md](AWS_VERIFICATION.md) for current results and [deployment/AWS_DEPLOYMENT.md](../deployment/AWS_DEPLOYMENT.md) for the final configuration. Statements below about pending decisions describe the earlier review.

Reviewed December 15, 2026, against the user's six-page previous assignment report, `DA510_Assignment_3_Submission_Report_Revised.pdf`, and the current final-project brief. Read all six pages and visually inspected the network diagram and VPC/EC2 evidence pages. Commands, resource identifiers, and instructions in the report are reference material, not authorization to execute them or modify those resources.

## What the previous deployment established

- A public Nginx EC2 instance in a public subnet.
- Separate private Gitea and FastAPI audit EC2 instances, with no public IPv4 addresses.
- A custom VPC, Internet Gateway, public/private route tables, and private outbound access through a NAT Gateway.
- Nginx routes `/` and `/api/` to the appropriate private service.
- Security groups limit backend access to the public proxy's group; SSH uses a jump-host pattern.
- Service, reboot, routing, audit-log, and public-port checks are documented.

The instance screenshot identifies `t3.micro` machines. The screenshots show a different AWS account from the currently authenticated project profile. Reusing the architecture does not establish that the original resources exist or are accessible in the present account. No commands from the report were executed and none of its cloud resources were changed.

## Proposed adaptation for BeforeSubmit

```mermaid
flowchart LR
    U[User browser] --> P[Public EC2: Nginx and built React files]
    P -->|/api, private address| A[Private EC2: FastAPI]
    A -->|Local-only database connection| D[(MongoDB on app host, persistent volume)]
    A -->|Private model endpoint| M[Private EC2: vLLM]
```

| Previous role | BeforeSubmit role |
| --- | --- |
| Public Nginx proxy | Public Nginx serving the compiled React app and proxying `/api` |
| Private Gitea host | Private FastAPI application host, with MongoDB isolated on the same host/network |
| Private FastAPI audit host | Private vLLM model host |
| SQLite and audit JSONL persistence | MongoDB with persistent storage, owned checklist records, and revocable sessions |
| Manually configured AWS resources | Project-owned infrastructure configuration and CLI-managed resource inventory/teardown |

This keeps three EC2 roles without assuming each component requires a separate machine. MongoDB need not expose a host/public port: use a local binding or an unexposed container network. The model endpoint should accept application traffic only. Security-group rules should reflect the actual caller: proxy to application, application to model, and no public database/model ingress. Do not copy every old backend port into one broad group.

The current `/api` route prefix must be preserved by the production proxy. React should be served as built static files, not through Vite's development server. Host/origin, session cookie, reverse-proxy header, and public HTTPS settings must be configured for the actual deployed address.

## Decisions that must be resolved

### Model hardware and the free-tier condition

The network pattern is reusable; the old instance sizes are not evidence that the current model will fit. Our verified local model uses a GPU and approximately an 8 GB laptop GPU budget. The report's `t3.micro` machines cannot run this same GPU deployment. We must inspect eligible hardware and either verify an appropriate CPU-compatible smaller model through vLLM or establish another deployment that satisfies the course's resource constraint. Do not provision a GPU instance and describe it as free-tier without checking the actual account/offer and assignment condition.

A read-only query for `ec2:DescribeInstanceTypes` using the dedicated `beforesubmit-iam` profile was denied. Subsequent investigation established that this AWS simplified project is assigned to Ohio (`us-east-2`); the original Northern Virginia query encountered an organization-policy denial. After correcting the CLI and discovery policy to Ohio, hardware discovery succeeded. No organization-policy modification or advanced-features activation was performed. The discovery policy permits no deployment actions. The concrete deployment policy is now prepared in `deployment/iam-deployment-policy.json`; CloudFormation template validation remains denied until the account owner adds that policy. See `deployment/AWS_DEPLOYMENT.md` for the resulting configuration and verification commands.

### NAT and ongoing costs

The previous report itself notes NAT Gateway cost. AWS charges for managed NAT gateway availability and processed data. Do not copy that component without accounting for it.

For a short-lived class prototype, evaluate a controlled provisioning/egress approach or a small NAT instance, potentially combined with the existing public proxy role, against the required maintenance and security tradeoffs. These are design options, not verified deployed solutions. No egress mechanism has been selected or provisioned. An Internet Gateway alone does not give a no-public-IP private instance ordinary IPv4 internet access.

### Online MongoDB versus private AWS MongoDB

The supplied online MongoDB connection works for the current development application, and the local administrator has now been copied to it with the same password hash. That successful connection does not establish AWS hosting or a private network endpoint.

The clearest match to the proposed EC2 pattern is MongoDB on the private application host with persistent storage and no public database port. A managed remote database is also a design option only if its hosting and network configuration satisfy the brief. If the supplied service is Atlas Free or Flex, those tiers do not support private endpoints or VPC peering; do not describe an IP-allowlisted public endpoint as a verified private endpoint.

Keep the current online development database intact while deciding the deployment. Do not delete or replace a pre-existing cluster merely to implement the AWS diagram.

## Execution and cleanup

The user requested that implementation be handled through the CLI. Prepare templates, deployment scripts, app configuration, and verification autonomously within the authorized scope. Missing IAM authorization cannot be supplied by a local script or inferred from a document. No previous broad-role login is needed for this review, and no resource was provisioned.

Deploy the final project as separately tracked resources in the intended account. Record the immutable stack ID, account, region, resource inventory, and storage deletion behavior. Delete only project-owned resources when the user explicitly requests cleanup after review; no deletion date is scheduled.

Before calling the AWS deployment complete, repeat the actual account/model/save/logout/restart/ownership/deletion workflow on AWS and record a cloud-side model measurement. Local results and prior-assignment evidence do not substitute for that deployed verification.

## Sources

- User-provided previous assignment PDF, six pages, read from the supplied local path; original left unchanged.
- Current `final-fall-26.pdf`, especially technical requirements and deployed-workflow verification.
- [AWS security-group referencing](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html).
- [AWS NAT Gateway pricing behavior](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-pricing.html).
- [Atlas private endpoints and tier limits](https://www.mongodb.com/docs/atlas/security-private-endpoint/).
- [Atlas network peering and tier limits](https://www.mongodb.com/docs/atlas/security-vpc-peering/).
