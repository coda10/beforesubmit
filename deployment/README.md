# Deployment

BeforeSubmit is live at **https://beforesubmit.3.16.203.8.sslip.io** in Ohio (`us-east-2`).

- [Architecture, CLI deployment and cleanup](AWS_DEPLOYMENT.md)
- [Cloud verification and measured model latency](../docs/AWS_VERIFICATION.md)
- [Five-minute demonstration outline](../docs/VIDEO_WALKTHROUGH.md)
- [Dedicated CLI profile setup](AWS_CLI_AND_CLEANUP.md)
- [Separate local GPU-model setup](LOCAL_MODEL.md)

The accepted deployment uses a public Nginx/React proxy, private FastAPI/MongoDB, and private CPU vLLM with pinned Qwen3-0.6B. AWS CLI/CloudFormation manage the assignment resources. Private state and credentials stay outside Git. No GitHub Actions setup is required.

The user will explicitly request deletion after marking; no deletion schedule exists. Cleanup targets the recorded stack and imported SSH public-key ID, then checks for project-tagged leftovers.
