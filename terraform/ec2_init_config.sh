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
DB_ADMIN_PASSWORD=${admin_db_pass}
DB_USER_PASSWORD=${user_db_pass}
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

setsebool -P httpd_can_network_connect on

mkdir -p /etc/cad/tls
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout /etc/cad/tls/key.pem -out /etc/cad/tls/cert.pem \
  -subj   "/CN=${eip}" -addext "subjectAltName=IP:${eip}"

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


# Load admin envs
source /etc/cad/db-admin.env

# Test postgres
PGPASSWORD="$DB_ADMIN_PASSWORD" psql -h "$DB_HOST" -U cadrdsdb -d cad -c "SELECT 1;"

# Create application database user
PGPASSWORD="$DB_ADMIN_PASSWORD" psql \
    -h "$DB_HOST" \
    -U cadrdsdb \
    -d cad \
    -v app_password="$DB_USER_PASSWORD" <<'SQL'

SELECT format(
    'CREATE ROLE cad_deploy LOGIN PASSWORD %L',
    :'app_password'
)
WHERE NOT EXISTS (
    SELECT FROM pg_roles WHERE rolname = 'cad_deploy'
)
\gexec

GRANT CONNECT ON DATABASE cad TO cad_deploy;
GRANT USAGE, CREATE ON SCHEMA public TO cad_deploy;
SQL

sudo -u cad-deploy mkdir -p /opt/cad/models/bert-base-ner


cat > /etc/cad/cad.env <<'EOF'
DB_HOST=${db_host}
DB_NAME=cad
USER_DB_NAME=cad_deploy
USER_DB_PASSWORD=${user_db_pass}
FLASK_SECRET_KEY=${flask_secret_key}
COGNITO_CLIENT_ID=${cognito_client_id}
COGNITO_CLIENT_SECRET=${cognito_client_secret}
COGNITO_USER_POOL_ID=${cognito_user_pool_id}
COGNITO_ISSUER=https://cognito-idp.us-east-1.amazonaws.com/${cognito_user_pool_id}
MODEL_PATH=/opt/cad/models/bert-base-ner
COGNITO_DOMAIN=${cognito_domain}
EOF



chown cad-deploy:cad-deploy /etc/cad/cad.env
chmod 600 /etc/cad/cad.env

chown root:cad-deploy /etc/cad
chmod 750 /etc/cad

mkdir -p /var/log/cad
chown cad-deploy:cad-deploy /var/log/cad

# Launch the server and app
sudo -u cad-deploy bash -c '
  set -a
  source /etc/cad/cad.env
  set +a

  exec /opt/cad/venv/bin/gunicorn --timeout 300 --workers 1 --access-logfile /var/log/cad/access.log --error-logfile /var/log/cad/error.log --capture-output --pythonpath /opt/cad/src --bind 127.0.0.1:8008 "data_labeller.app:create_application()"
'