# AWS CLI and project cleanup

Decision recorded December 15, 2026: manage the future AWS deployment through AWS CLI and infrastructure configuration in this repository. The user will explicitly say when to delete it after exams and review. There is no deletion deadline or scheduled cleanup.

## Current state

- AWS CLI v2.44.0 was installed for the current Windows user using the official, digitally signed Amazon installer.
- No AWS profiles were configured when installation was verified.
- No AWS resources have been created by this project or this setup step. No cleanup schedule exists.
- The application and model currently run locally. Installing the CLI does not deploy them or establish free-tier eligibility for a cloud model server.

## Sign in privately

Open a new PowerShell terminal so the installed CLI is on PATH:

```powershell
aws --version
aws login --profile beforesubmit
```

Follow the AWS sign-in prompts using the intended course account/role. If AWS asks for a region, select the intended deployment region; we must verify it before creating resources. The CLI sign-in command supports browser-based console authentication. If the account requires a different organization-specific method, configure that method under the same dedicated profile instead. Do not paste passwords, access keys, session tokens, or login codes into chat or the repository.

Verify access without changing cloud resources:

```powershell
.\scripts\aws-context.ps1
```

The helper locates AWS CLI even before this terminal's PATH refreshes, lists profile names, and queries STS identity only when the project profile exists. It does not create, delete, or alter resources and does not display credential files.

## Deployment must be designed for teardown

Before provisioning:

1. Verify the dedicated profile's actual AWS account and chosen region.
2. Put project-owned resources in a named CloudFormation stack, with a `Project=beforesubmit` tag where supported.
3. Record the actual immutable stack ID, account, region, and owned resource IDs under the ignored `deployment/state/` directory. Keep templates and parameter placeholders in Git, but never credentials.
4. Avoid creating untracked resources. Record unavoidable resources outside the stack explicitly. Do not adopt unrelated resources into the project or treat an entire AWS account as disposable.
5. Set deliberate deletion behavior for demo storage. Inspect retention/snapshot policies and dependencies before claiming the deployment can be completely removed. Deploy-time configuration will identify the exact compute, storage, networking, logging, and IAM resources involved.

No deployment architecture or AWS hardware has been selected yet, so there is not yet a deployed stack or tested teardown script. The cloud vLLM hardware/free-tier question remains open.

## When the user says to delete

The later teardown will:

1. Recheck the account, region, immutable stack ID, and recorded project resource inventory.
2. Delete the verified BeforeSubmit stack using AWS CLI and wait for deletion completion.
3. Inspect deletion failures and project-specific leftovers, including retained volumes/snapshots, allocated addresses, logs, buckets, and any separately created resources, as applicable to the actual architecture.
4. Remove only resources verified to belong to this project, then record the outcome. Keep local source, GitHub history, and unrelated AWS workloads intact.

Illustrative commands for a future recorded stack (not executable project configuration yet):

```text
aws cloudformation delete-stack --profile beforesubmit --region <recorded-region> --stack-name <recorded-stack-id>
aws cloudformation wait stack-delete-complete --profile beforesubmit --region <recorded-region> --stack-name <recorded-stack-id>
```

CloudFormation deletion can fail or leave retained resources behind. A successful command submission is not proof that all chargeable resources disappeared. The final inventory check is required; AWS CLI itself is not a spending cap. No automatic deletion is armed, and no resources should be deleted until the user explicitly requests it.

Sources: [AWS CLI installation](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html), [CLI browser sign-in](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html), and [CloudFormation stack deletion and retained resources](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-console-delete-stack.html).
