from dotenv import load_dotenv

load_dotenv()


def test_smoke_landing_page_200():
    from data_labeller.app import create_application
    app = create_application()
    client = app.test_client()
    r = client.get("/")
    assert r.status_code == 200


def test_integration_user_page_requires_login():
    from data_labeller.app import create_application
    app = create_application()
    client = app.test_client()
    r = client.get("/user")
    assert r.status_code == 302
    assert "/login" in r.headers["Location"]