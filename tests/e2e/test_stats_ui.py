import uuid

import pytest
import requests
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

PASSWORD = "SecurePass123!"


def _create_user_and_token(base_url: str) -> dict:
    suffix = uuid.uuid4().hex[:10]
    user = {
        "username": f"user_{suffix}",
        "email": f"user_{suffix}@example.com",
        "first_name": "Test",
        "last_name": "User",
        "password": PASSWORD,
        "confirm_password": PASSWORD,
    }
    resp = requests.post(f"{base_url}auth/register", json=user, timeout=10)
    assert resp.status_code == 201, resp.text
    login = requests.post(
        f"{base_url}auth/login",
        json={"username": user["username"], "password": PASSWORD},
        timeout=10,
    )
    assert login.status_code == 200, login.text
    return login.json()


@pytest.fixture
def dashboard(page: Page, fastapi_server: str) -> Page:
    tokens = _create_user_and_token(fastapi_server)
    page.goto(f"{fastapi_server}login")
    page.evaluate(
        """(t) => {
            localStorage.setItem('access_token', t.access_token);
            localStorage.setItem('refresh_token', t.refresh_token);
            localStorage.setItem('username', t.username);
        }""",
        tokens,
    )
    page.goto(f"{fastapi_server}dashboard")
    return page


def _add_calculation(page: Page, calc_type: str, inputs: str):
    page.select_option("#calcType", calc_type)
    page.fill("#calcInputs", inputs)
    page.click("#calculationForm button[type=submit]")


# ---------------------------------------------------------------- positive --
def test_new_user_sees_empty_statistics(dashboard: Page):
    expect(dashboard.locator("#statTotal")).to_have_text("0")
    expect(dashboard.locator("#statMostUsed")).to_have_text("-")


def test_statistics_update_after_adding_calculations(dashboard: Page):
    _add_calculation(dashboard, "addition", "10, 5")
    expect(dashboard.locator("#statTotal")).to_have_text("1")
    expect(dashboard.locator("#statAvgResult")).to_have_text("15")

    _add_calculation(dashboard, "addition", "1, 2, 3")
    expect(dashboard.locator("#statTotal")).to_have_text("2")
    expect(dashboard.locator("#statAvgOperands")).to_have_text("2.5")
    expect(dashboard.locator("#statMostUsed")).to_have_text("addition")
    expect(dashboard.locator("#statByType")).to_contain_text("addition: 2")


def test_statistics_update_after_delete(dashboard: Page):
    _add_calculation(dashboard, "subtraction", "9, 4")
    expect(dashboard.locator("#statTotal")).to_have_text("1")

    row = dashboard.locator("#calculationsTable tr", has_text="Subtraction")
    dashboard.once("dialog", lambda dialog: dialog.accept())
    row.get_by_role("button", name="Delete").click()
    expect(dashboard.locator("#statTotal")).to_have_text("0")


# ---------------------------------------------------------------- negative --
def test_invalid_input_does_not_change_statistics(dashboard: Page):
    _add_calculation(dashboard, "addition", "abc")
    expect(dashboard.locator("#errorMessage")).to_contain_text("at least two valid numbers")
    expect(dashboard.locator("#statTotal")).to_have_text("0")


def test_statistics_endpoint_requires_token(fastapi_server: str):
    resp = requests.get(f"{fastapi_server}calculations/stats", timeout=10)
    assert resp.status_code == 401
