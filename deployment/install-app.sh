#!/bin/bash
set -euo pipefail
cd /opt/beforesubmit
tar -xzf /home/ubuntu/beforesubmit-app.tar.gz
venv/bin/pip install --disable-pip-version-check -r backend/requirements.txt
id beforesubmit >/dev/null 2>&1 || useradd --system --home-dir /opt/beforesubmit --shell /usr/sbin/nologin beforesubmit
cat > backend/.env <<EOF
MONGODB_URI=mongodb://127.0.0.1:27017
MONGODB_DATABASE=beforesubmit
VLLM_BASE_URL=http://10.74.2.20:8001/v1
VLLM_MODEL=Qwen/Qwen2.5-1.5B-Instruct
VLLM_TIMEOUT_SECONDS=300
VLLM_MAX_OUTPUT_TOKENS=1536
COOKIE_SECURE=true
ALLOWED_ORIGINS=["https://${1}"]
EOF
chown -R beforesubmit:beforesubmit /opt/beforesubmit
chmod 600 backend/.env
cat > /etc/systemd/system/beforesubmit-api.service <<'UNIT'
[Unit]
Description=BeforeSubmit API
After=network-online.target docker.service
Wants=network-online.target
[Service]
User=beforesubmit
Group=beforesubmit
WorkingDirectory=/opt/beforesubmit/backend
ExecStart=/opt/beforesubmit/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips=10.74.1.10
Restart=always
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
UMask=0077
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable beforesubmit-api
systemctl restart beforesubmit-api
