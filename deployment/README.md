# Deployment

AWS configuration and private vLLM deployment instructions will live here. No cloud resources have been provisioned.

See [AWS CLI preparation and cleanup](AWS_CLI_AND_CLEANUP.md) for profile setup and the planned project-scoped teardown. The user will explicitly tell us when to delete the deployment; no deletion schedule exists. The [local model setup](LOCAL_MODEL.md) covers the current Docker/vLLM server.

Before implementation, verify that a suitable open-weight model can run through vLLM on AWS hardware permitted by the assignment and available under the account's free-tier allowance.

The deployment documentation must eventually include:

- An architecture sketch and public/private endpoint boundaries.
- Model deployment and application configuration with secret placeholders.
- Database initialization and the exact one-time administrator setup command.
- Application startup, restart, and shutdown instructions.
- Verification of authentication, authorization, persistence, and deleted-account access revocation.
- A measured application-to-vLLM request with model name and measurement context.
- Steps to shut down resources that incur charges.
