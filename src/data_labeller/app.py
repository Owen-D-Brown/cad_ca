import os
from authlib.integrations.flask_client import OAuth
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from flask import Flask, Blueprint, render_template, url_for, current_app, redirect, session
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

    #app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)
    app.config["SESSION_COOKIE_SECURE"] = True

    app.register_blueprint(blueprint)
    return app

@blueprint.get("/")
def get_landing_page():
    result_no = db.session.execute(text("SELECT 1")).scalar()
    return render_template(
        "landing_page.html",
        scalar=result_no,
        user=session.get("user"),
    )


@blueprint.get("/login")
def get_login():
    redirect_uri = url_for("main.auth_callback", _external=True)
    return current_app.extensions["oauth"].cognito.authorize_redirect(redirect_uri)


@blueprint.get("/auth/callback")
def auth_callback():
    token = current_app.extensions["oauth"].cognito.authorize_access_token()
    session["user"] = token["userinfo"]
    return redirect(url_for("main.get_landing_page"))


@blueprint.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.get_landing_page"))


if __name__ == "__main__":
    create_application().run(debug=False)
