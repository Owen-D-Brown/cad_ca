import secrets
from pydoc import render_doc

from flask_wtf.csrf import CSRFProtect
from flask import Flask, Blueprint, render_template

blueprint = Blueprint("main", __name__
                      )
def create_application():
    app = Flask(__name__)
    app.secret_key = secrets.token_hex(32)
    csrf = CSRFProtect()
    csrf.init_app(app)
    app.register_blueprint(blueprint)
    return app

@blueprint.get("/")
def get_landing_page():
    return render_template("landing_page.html")

if __name__ == "__main__":
    create_application().run(debug=False)