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


def test_rescan_replaces_predicted_labels(page, pw_server):
    login(page, pw_server)
    upload(page, pw_server, "Barack Obama visited London.")
    page.get_by_role("link", name="View project").first.click()

    potential = page.locator(".card", has_text="Potential labels")
    confirmed = page.locator(".card", has_text="Confirmed labels")

    count = potential.locator("tbody tr").count()
    potential.get_by_role("button", name="Confirm").first.click()
    expect(potential.locator("tbody tr")).to_have_count(count - 1)

    page.get_by_role("button", name="Rescan project").click()

    expect(potential.locator("tbody tr")).to_have_count(count)
    expect(confirmed.locator("tbody tr")).to_have_count(1)