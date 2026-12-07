import os
from authlib.integrations.flask_client import OAuth

from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from flask import Flask, Blueprint, render_template, url_for, current_app
from sqlalchemy import text

blueprint = Blueprint("main", __name__)
load_dotenv()
db = SQLAlchemy()

def create_application():
    app = Flask(__name__)
    app.secret_key = os.environ["FLASK_SECRET_KEY"]
    csrf = CSRFProtect()
    csrf.init_app(app)
    from sqlalchemy import URL

    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["USER_DB_NAME"],
        password=os.environ["USER_DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=5432,
        database=os.environ["DB_NAME"],
        query={"connect_timeout": "5"}
    )
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    db.init_app(app)

    # OAUTH
    """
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
    """
    app.register_blueprint(blueprint)
    return app

# test
@blueprint.get("/")
def get_landing_page():
    print("1. Route reached")

    print("2. Attempting database query")

    result = db.session.execute(text("SELECT 1"))
    result_no = result.scalar()
    #print(f"3. Database returned: {result.scalar()}")

    return render_template("landing_page.html", scalar=result_no)

@blueprint.get("/login")
def get_login():
    #redirect_uri = url_for("main.auth_callback", _external=True)
    #return current_app.extensions["oauth"].cognito.authorize_redirect(redirect_uri)
    pass
"""
@blueprint.get("/auth/callback")
def auth_callback():
    token = current_app.extensions["oauth"].cognito.authorize_access_token()
    user_info = token["userinfo"]
    return {
        "sub": user_info["sub"],
        "email": user_info.get("email"),
        "email_verified": user_info.get("email_verified")
    }
"""
if __name__ == "__main__":
    create_application().run(debug=False)