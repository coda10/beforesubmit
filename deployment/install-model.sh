#!/bin/bash
set -euo pipefail
# This runs only on the recorded assignment model instance. The cache persists.
docker rm -f beforesubmit-model >/dev/null 2>&1 || true
docker run -d --name beforesubmit-model --label Project=beforesubmit --restart unless-stopped --shm-size=1g -p 8001:8001 \
  -e VLLM_CPU_KVCACHE_SPACE=1 -e OMP_NUM_THREADS=2 -e VLLM_CPU_OMP_THREADS_BIND=0-1 \
  -e HF_HUB_DISABLE_TELEMETRY=1 -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 \
  -v /var/lib/beforesubmit/model-cache:/root/.cache/huggingface \
  vllm/vllm-openai-cpu:v0.21.0-x86_64@sha256:eb680690f111f2b26316265716218f31ce0a0f83efdcac1821fc6caeed41baea \
  Qwen/Qwen3-0.6B --revision c1899de289a04d12100db370d81485cdf75e47ca \
  --served-model-name Qwen/Qwen3-0.6B --host 0.0.0.0 --port 8001 \
  --dtype bfloat16 --max-model-len 8192 --max-num-seqs 1 --max-num-batched-tokens 512 \
  --enforce-eager --generation-config vllm --no-enable-log-requests
