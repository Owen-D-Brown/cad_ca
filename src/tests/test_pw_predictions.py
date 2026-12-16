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


def upload(page, pw_server, text):
    page.goto(f"{pw_server}/user")
    page.get_by_role("button", name="Upload project").click()
    page.locator("#uploadModal input[type=file]").set_input_files(
        {"name": "sample.txt", "mimeType": "text/plain", "buffer": text.encode()}
    )
    page.get_by_role("button", name="Upload", exact=True).click()
    expect(page).to_have_url(f"{pw_server}/user")


def open_new_project(page, pw_server, text):
    upload(page, pw_server, text)
    page.get_by_role("link", name="View project").first.click()


def test_confirm_predicted_label(page, pw_server):
    login(page, pw_server)
    open_new_project(page, pw_server, "Barack Obama visited London.")

    potential = page.locator(".card", has_text="Potential labels")
    confirmed = page.locator(".card", has_text="Confirmed labels")

    name = potential.locator("tbody tr").first.locator("td").first.inner_text()
    potential.get_by_role("button", name="Confirm").first.click()

    expect(confirmed.get_by_text(name, exact=True)).to_be_visible()


def test_delete_confirmed_label(page, pw_server):
    login(page, pw_server)
    open_new_project(page, pw_server, "Barack Obama visited London.")

    potential = page.locator(".card", has_text="Potential labels")
    confirmed = page.locator(".card", has_text="Confirmed labels")

    potential.get_by_role("button", name="Confirm").first.click()
    confirmed.get_by_role("button", name="Delete").first.click()

    expect(confirmed.get_by_text("No labels.")).to_be_visible()