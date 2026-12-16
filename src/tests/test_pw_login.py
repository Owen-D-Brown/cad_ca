import re
from playwright.sync_api import expect

USERNAME = "testingaccount"
PASSWORD = "SecurePassword123!"


def test_login_success_lands_on_user_page(page, pw_server):
    page.goto(f"{pw_server}/login")
    page.get_by_label("Username").fill(USERNAME)
    page.get_by_role("button", name="Next").click()
    page.get_by_label("Password", exact=True).fill(PASSWORD)
    page.get_by_role("button", name="continue").click()

    expect(page).to_have_url(f"{pw_server}/user")
    expect(page.get_by_role("heading", name="Your projects")).to_be_visible()
    expect(page.get_by_role("link", name="Logout")).to_be_visible()


def test_login_wrong_password_stays_on_cognito(page, pw_server):
    page.goto(f"{pw_server}/login")
    page.get_by_label("Username").fill(USERNAME)
    page.get_by_role("button", name="Next").click()
    page.get_by_label("Password", exact=True).fill("WrongPassword123!")
    page.get_by_role("button", name="continue").click()

    expect(page.get_by_text("Invalid input: Incorrect username or password.", exact=True)).to_be_visible()
    expect(page).to_have_url(re.compile(r"amazoncognito\.com"))