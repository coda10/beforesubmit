# Local vLLM server

This configuration is for local development on an NVIDIA GPU with Docker Desktop's Linux engine and GPU access. It does not provision AWS resources.

```powershell
docker desktop start --detach
docker compose -f deployment/compose.local-model.yml up -d
docker compose -f deployment/compose.local-model.yml logs --tail 60 vllm
```

The first start downloads the container image and public Qwen3-1.7B model weights. The model cache is stored in a named Docker volume so later starts reuse the download. GPU support, memory settings, and structured output must be verified on the actual machine before reporting success.

The host endpoint is `http://127.0.0.1:8001/v1`, published only on loopback. The service listens on port 8000 inside its container; the application API remains on host port 8000. The frontend never receives the model address or credentials.

Configuration uses the official `vllm/vllm-openai:v0.13.0` image, Qwen3-1.7B, an 8,192-token context, one active sequence, eager execution, Triton attention, and 70% GPU memory utilization. Request-content logging and optional usage telemetry are disabled. These are initial settings for the available 8 GB laptop GPU, subject to actual verification.

Backend settings and placeholders are in `backend/.env.example`. Actual keys belong only in the untracked `.env`. The default local loopback server does not require an API key. Public exposure and cloud deployment are outside this configuration.

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
Invoke-RestMethod http://127.0.0.1:8001/v1/models
```

Stop only the project model service when finished:

```powershell
docker compose -f deployment/compose.local-model.yml stop
```

`down` removes the project container/network but preserves model-cache volumes by default. Do not use `down -v` unless intentionally removing the downloaded caches. Other Docker applications do not need to be stopped.

References: [vLLM Docker deployment](https://docs.vllm.ai/en/latest/deployment/docker/), [structured outputs](https://docs.vllm.ai/en/latest/features/structured_outputs/), and [Qwen3-1.7B model card](https://huggingface.co/Qwen/Qwen3-1.7B).
