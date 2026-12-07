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
cat > /etc/cad/db-admin.env <<'EOF'
DB_HOST=${db_host}
DB_NAME=cad
DB_ADMIN_USER=cadrdsdb
DB_ADMIN_PASSWORD=${db_pass}
DB_APP_PASSWORD=${db_app_pass}
EOF

chown root:root /etc/cad/db-admin.env
chmod 600 /etc/cad/db-admin.env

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

# Load admin envs
source /etc/cad/db-admin.env

# Test postgres
PGPASSWORD="${db_pass}" psql -h "${db_host}" -U cadrdsdb -d cad -c "SELECT 1;"

# Create application database user
PGPASSWORD="${db_pass}" psql \
    -h "${db_host}" \
    -U cadrdsdb \
    -d cad \
    -v app_password="${db_app_pass}" <<'SQL'

SELECT format(
    'CREATE ROLE cad_deploy LOGIN PASSWORD',
    :'app_password'
)
WHERE NOT EXISTS (
    SELECT FROM pg_roles WHERE rolname = 'cad_deploy'
)
\gexec

GRANT CONNECT ON DATABASE cad TO cad_deploy;
GRANT USAGE, CREATE ON SCHEMA public TO cad_deploy;

GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA public TO cad_deploy;

GRANT USAGE, SELECT, UPDATE
ON ALL SEQUENCES IN SCHEMA public TO cad_deploy;



GRANT CONNECT ON DATABASE cad TO cad_deploy;
GRANT USAGE, CREATE ON SCHEMA public TO cad_deploy;

SQL

cat > /etc/cad/cad.env <<'EOF'
DB_HOST=${db_host}
DB_NAME=cad
DB_USER=cad_deploy
DB_PASSWORD=${db_app_pass}
FLASK_SECRET_KEY=${flask_secret_key}
EOF

chown cad-deploy:cad-deploy /etc/cad/cad.env
chmod 600 /etc/cad/cad.env

chown root:cad-deploy /etc/cad
chmod 750 /etc/cad