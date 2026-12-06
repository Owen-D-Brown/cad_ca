#!/bin/bash

set -e

# Update box
dnf update -y

# Install system dependencies
dnf install -y python3.12 python3.12-pip nginx git

# Create user for the app
useradd --system --create-home --shell /sbin/nologin cad-deploy

# Create config dir
mkdir -p /etc/cad

# Perms
chown root:root /etc/cad
chmod 700 /etc/cad


# REMEMBER TO SUPRESS OUTPUT - ACTIONS CONSOLE

# Write database credentials
cat > /etc/cad/cad.env <<'EOF'
DB_HOST=${db_host}
DB_NAME=cad
DB_USER=cadrdsdb
DB_PASSWORD=${db_pass}
FLASK_SECRET_KEY=${flask_secret_key}
EOF

chown root:root /etc/cad/cad.env
chmod 600 /etc/cad/cad.env

# Create directory for the app
mkdir -p /opt/cad
chown cad-deploy:cad-deploy /opt/cad

# Clone the app
sudo -u cad-deploy git clone --branch main https://github.com/Owen-D-Brown/cad_ca.git /opt/cad

# Create venv
sudo -u cad-deploy python3.12 -m venv /opt/cad/venv

# Install deps
sudo -u cad-deploy /opt/cad/venv/bin/pip install -r /opt/cad/requirements.txt

# sed out the default server that conflicts on port 80
sed -i 's/^        listen       80;/#        listen       80;/' /etc/nginx/nginx.conf
sed -i 's/^        listen       \[::\]:80;/#        listen       [::]:80;/' /etc/nginx/nginx.conf
# Configure Nginx
cp /opt/cad/server_configs/cad.conf /etc/nginx/conf.d/cad.conf

# Validate Nginx config
nginx -t

# Enable Nginx
systemctl enable nginx
systemctl start nginx

# Considering a systemd service unit here for actual visualse on the server, but idk if its worth it with 4 hour lab times

dnf install -y postgresql

# Set SE bool to let nginx relay to the gunicorn port
setsebool -P httpd_can_network_relay on

# Launch the server and app
sudo -u cad-deploy /opt/cad/venv/bin/gunicorn --workers 2 --pythonpath /opt/cad/src --bind 127.0.0.1:8008 'data_labeller.app:create_application()' --daemon

# Test postgres
PGPASSWORD="${db_pass}" psql -h "${db_host}" -U cadrdsdb -d cad -c "SELECT 1;"