import os

from authlib.integrations.flask_client import OAuth
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect
from flask import Flask, Blueprint, render_template, url_for, current_app, redirect, session, request, abort, flash
from sqlalchemy import text
from data_labeller.db import db
from data_labeller.ner.download_model import download_ner_model
from data_labeller.ner.process_projects import load_ner, predict
from data_labeller.repositories.postgres_dao import create_tables, get_or_create_user, DbStatus, save_project, \
    get_projects, get_project, confirm_project_label, delete_project_label, update_potential_labels, \
    delete_project_record

blueprint = Blueprint("main", __name__)
load_dotenv()

def create_application():
    app = Flask(__name__)
    app.secret_key = os.environ["FLASK_SECRET_KEY"]
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
    csrf = CSRFProtect()
    csrf.init_app(app)
    download_ner_model()
    load_ner()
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
    create_tables(app)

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

    # Configure HTTPs trust for the ngninx proxy.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)

    # True for prod
    app.config["SESSION_COOKIE_SECURE"] = False
    app.config["TEMPLATES_AUTO_RELOAD"] = True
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
    userinfo = token["userinfo"]

    result = get_or_create_user(userinfo["sub"])
    if result.status is DbStatus.FAILED or result.user is None:
        return "Please log in again.", 500

    session["user_id"] = result.user.id
    session["user"] = {
        "email": userinfo.get("email"),
        "name": userinfo.get("name")
    }

    return redirect(url_for("main.get_user_page"))

@blueprint.get("/user")
def get_user_page():
    user = session.get("user")
    user_id = session.get("user_id")
    if user is None or user_id is None:
        return redirect(url_for("main.get_login"))

    projects = get_projects(user_id)
    return render_template("user_page.html", user=user, projects=projects)


@blueprint.get("/logout")
def logout():
    session.clear()
    logout_uri = url_for("main.get_landing_page", _external=True)
    return redirect(
        f'{os.environ["COGNITO_DOMAIN"]}/logout'
        f'?client_id={os.environ["COGNITO_CLIENT_ID"]}'
        f'&logout_uri={logout_uri}'
    )
@blueprint.get("/projects/<int:project_id>")
def view_project(project_id):
    user = session.get("user")
    user_id = session.get("user_id")

    if user is None or user_id is None:
        return redirect(url_for("main.get_login"))

    project = get_project(user_id, project_id)

    if project is None:
        abort(404)

    return render_template("view_project.html", user=user, project=project)

@blueprint.post("/projects/<int:project_id>/labels/<int:label_index>/confirm")
def confirm_label(project_id, label_index):
    user_id = session.get("user_id")
    user = session.get("user")

    if user_id is None or user is None:
        return redirect(url_for("main.get_login"))

    result = confirm_project_label(user_id, project_id, label_index)

    if result.status is DbStatus.FAILED:
        return "an error has occured", 500

    return redirect(url_for("main.view_project", project_id=project_id))

@blueprint.post("/rescan_project/<int:project_id>")
def rescan_project(project_id):
    content = get_project(session.get("user_id"), project_id).content
    labels = predict(content)
    user_id = session.get("user_id")
    result = update_potential_labels(user_id, project_id, labels)
    if result.status is DbStatus.FAILED:
        return "an error has occured", 500
    return redirect(url_for("main.view_project", project_id=project_id))


@blueprint.post("/projects/<int:project_id>/delete")
def delete_project(project_id):
    user = session.get("user")
    user_id = session.get("user_id")

    result = delete_project_record(user_id, project_id)
    if result.status is DbStatus.FAILED:
        return "an error has occurred"
    return redirect(url_for("main.get_user_page"))

@blueprint.post("/projects/<int:project_id>/labels/<int:label_index>/delete")
def delete_label(project_id, label_index):
    user_id = session.get("user_id")
    user = session.get("user")

    if user_id is None or user is None:
        return redirect(url_for("main.get_login"))

    result = delete_project_label(user_id, project_id, label_index)


    if result.status is DbStatus.FAILED:
        return "an error has occured", 500

    return redirect(url_for("main.view_project", project_id=project_id))

@blueprint.post("/upload")
def upload_project():

    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("main.get_login"))

    file = request.files.get("file")

    if file is None:
        abort(400)

    if not file.filename.lower().endswith(".txt"):
        abort(400)

    raw = file.read(1024 * 1024 + 1)
    try:
        content = raw.decode("utf-8")

    except UnicodeDecodeError:
        abort(400)
    labels = predict(content)
    result = save_project(user_id, content, labels)
    if result.status is DbStatus.FAILED:
        return "upload failed", 500
    return redirect(url_for("main.get_user_page"))

@blueprint.app_errorhandler(413)
def too_large(error):
    return "File too large", 413

if __name__ == "__main__":
    create_application().run(debug=False)
