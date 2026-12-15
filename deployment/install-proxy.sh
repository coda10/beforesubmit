#!/bin/bash
set -euo pipefail
domain="$1"
install -d -m 755 /var/www/beforesubmit
tar -xzf /home/ubuntu/beforesubmit-static.tar.gz -C /var/www/beforesubmit
cat > /etc/nginx/sites-available/beforesubmit <<EOF
server {
    listen 80;
    server_name ${domain};
    root /var/www/beforesubmit;
    index index.html;
    client_max_body_size 128k;
    add_header X-Content-Type-Options nosniff always;
    add_header Referrer-Policy same-origin always;
    add_header X-Frame-Options DENY always;
    location /api/ {
        proxy_pass http://10.74.2.10:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$remote_addr;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_connect_timeout 10s;
        proxy_read_timeout 310s;
        proxy_send_timeout 310s;
    }
    location / { try_files \$uri \$uri/ /index.html; }
}
EOF
ln -sf /etc/nginx/sites-available/beforesubmit /etc/nginx/sites-enabled/beforesubmit
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx
certbot --nginx -d "$domain" --register-unsafely-without-email --agree-tos --redirect --non-interactive
