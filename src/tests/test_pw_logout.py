import re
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


def test_logout_redirects_to_landing_page(page, pw_server):
    login(page, pw_server)

    page.get_by_role("link", name="Logout").click()

    expect(page).to_have_url(f"{pw_server}/")
    expect(page.get_by_role("link", name="Login", exact=True)).to_be_visible()

def test_logout_blocks_authenticated_resources(page, pw_server):
    login(page, pw_server)

    page.get_by_role("link", name="Logout").click()
    expect(page).to_have_url(f"{pw_server}/")

    page.goto(f"{pw_server}/user")

    expect(page).not_to_have_url(f"{pw_server}/user")
    expect(page).to_have_url(re.compile(r"amazoncognito\.com"))