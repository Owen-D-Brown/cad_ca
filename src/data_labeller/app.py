import os
from authlib.integrations.flask_client import OAuth

from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect
from flask import Flask, Blueprint, render_template, url_for, current_app

blueprint = Blueprint("main", __name__)
load_dotenv()

def create_application():
    app = Flask(__name__)
    app.secret_key = os.environ["FLASK_SECRET_KEY"]
    csrf = CSRFProtect()
    csrf.init_app(app)

    # OAUTH

    oauth = OAuth(app)
    oauth.register(
        name="cognito",
        client_id=os.environ["COGNITO_CLIENT_ID"],
        client_secret=os.environ["COGNITO_CLIENT_SECRET"],
        server_metadata_url=f'{os.environ["COGNITO_ISSUER"]}/.well-known/openid-configuration',
        client_kwargs={
            "scope": "openid email profile"
        }
    )
    app.extensions["oauth"] = oauth
    app.register_blueprint(blueprint)
    return app

@blueprint.get("/")
def get_landing_page():
    return render_template("landing_page.html")

@blueprint.get("/login")
def get_login():
    redirect_uri = url_for("main.auth_callback", _external=True)
    return current_app.extensions["oauth"].cognito.authorize_redirect(redirect_uri)

@blueprint.get("/auth/callback")
def auth_callback():
    token = current_app.extensions["oauth"].cognito.authorize_access_token()
    user_info = token["userinfo"]
    return {
        "sub": user_info["sub"],
        "email": user_info.get("email"),
        "email_verified": user_info.get("email_verified")
    }
if __name__ == "__main__":
    create_application().run(debug=False)