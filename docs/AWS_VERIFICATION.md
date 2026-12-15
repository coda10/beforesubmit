# AWS verification status

## Completed

- Dedicated IAM profile authenticated; no root/broad-role fallback used.
- Project's assigned region confirmed as Ohio (`us-east-2`). Hardware and official Ubuntu image discovery succeed in this region.
- AWS describes `m7i-flex.large` as free-tier eligible, with 2 vCPUs and 8 GiB RAM. Account credits, actual charges and model fit still require deployed verification.
- Three-instance CloudFormation template and CLI deploy/install/delete scripts prepared.
- Official CPU vLLM v0.21.0 image and Qwen2.5-1.5B-Instruct model pinned by digest/revision.
- Production frontend build passed; 15 frontend tests passed after extending the generation timeout for CPU inference.
- Application upload bundles use explicit source/build allowlists and contain no `.env` files.
- Administrator copied to the online development MongoDB earlier; identical username, role and password hash verified. AWS administrator migration will happen only after the private AWS database exists.

## Current blocker

AWS denies `cloudformation:ValidateTemplate` because the IAM user has no identity-based allow for that operation. The account owner must create and attach the prepared customer-managed deployment policy; it exceeds the user inline-policy size limit. No AWS instance or stack has been launched. This is an AWS authorization denial, not a local automatic-approval rejection.

## Pending evidence

- Successful stack creation, immutable resource inventory and public HTTPS URL.
- Private API/MongoDB and model instances with no public IP addresses.
- Actual CPU model initialization and structured checklist generation.
- Cloud model latency/token measurements.
- User login, administrator operations, owner isolation, restart persistence, logout and account-deletion revocation on the AWS deployment.
- User's administrator password-login browser walkthrough.

Run `python deployment/verify_aws.py` after installation; it records actual results under ignored `deployment/state/verification.json`. Update this document with measured evidence after it passes. Existing local verification is documented separately and must not be presented as cloud verification.
