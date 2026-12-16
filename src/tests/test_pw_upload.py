from playwright.sync_api import expect

USERNAME = "testingaccount"
PASSWORD = "SecurePassword123!"


def login(page, pw_server):
    page.goto(f"{pw_server}/login")
    page.get_by_label("Username").fill(USERNAME)
    page.get_by_role("button", name="Next").click()
    page.get_by_label("Password", exact=True).fill(PASSWORD)
    page.get_by_role("button", name="continue").click()
    expect(page).to_have_url(f"{pw_server}/user")


def upload(page, pw_server, name, data):
    page.goto(f"{pw_server}/user")
    page.get_by_role("button", name="Upload project").click()
    page.locator("#uploadModal input[type=file]").set_input_files(
        {"name": name, "mimeType": "text/plain", "buffer": data}
    )
    with page.expect_response(lambda r: r.url.endswith("/upload")) as resp:
        page.get_by_role("button", name="Upload", exact=True).click()
    return resp.value.status


def test_upload_rejects_over_1mib(page, pw_server):
    login(page, pw_server)
    assert upload(page, pw_server, "big.txt", b"a" * (1024 * 1024 + 1)) == 413


def test_upload_rejects_non_txt(page, pw_server):
    login(page, pw_server)
    assert upload(page, pw_server, "notes.pdf", b"hello") == 400


def test_upload_saves_and_displays_document(page, pw_server):
    login(page, pw_server)
    upload(page, pw_server, "sample.txt", b"The cat sat on the mat.")

    expect(page).to_have_url(f"{pw_server}/user")
    expect(page.get_by_text("The cat sat on the mat.")).to_be_visible()

# REQ-05
def test_view_text_from_profile_page(page, pw_server):
    login(page, pw_server)
    upload(page, pw_server, "view.txt", b"Viewing this text")

    page.get_by_role("link", name="View project").first.click()
    expect(page.locator("#project-text")).to_have_text("Viewing this text")