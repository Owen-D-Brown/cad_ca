import threading

import pytest
from dotenv import load_dotenv
from werkzeug.serving import make_server

load_dotenv()


@pytest.fixture(scope="session")
def pw_server():
    from data_labeller.app import create_application

    app = create_application()
    server = make_server("127.0.0.1", 5000, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    yield "http://localhost:5000"

    server.shutdown()


@pytest.fixture(scope="session")
def seeded_user():
    return {
        "email": "owenbrown806@gmail.com",
        "password": "SecurePassword123!",
    }