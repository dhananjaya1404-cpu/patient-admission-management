
import os
import uuid
import pytest
from playwright.sync_api import sync_playwright, expect


FRONTEND_URL = "http://127.0.0.1:5501/index.html"


@pytest.fixture
def page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        browser_page = browser.new_page()
        browser_page.goto(FRONTEND_URL, wait_until="networkidle")
        expect(browser_page.get_by_role("heading", name="Patient Admissions")).to_be_visible()
        yield browser_page
        browser.close()

def add_test_patient(page):
    name = "Auto Test " + uuid.uuid4().hex[:6].upper().translate(str.maketrans("0123456789ABCDEF", "GHIJKLMNOPQRSTUV"))

    page.get_by_label("Patient name").fill(name)
    page.get_by_label("Age").fill("30")
    page.locator('select[name="gender"]').select_option(label="Male")
    page.locator('select[name="ward"]').select_option(label="General")
    page.locator('select[name="department"]').select_option(label="Cardiology")
    page.locator('select[name="doctor"]').select_option(label="Dr. Sharma")
    page.get_by_label("Admission date").fill("2025-01-15")

    page.get_by_role("button", name="Add patient").click()

    expect(page.get_by_text("Patient added successfully.")).to_be_visible()

    row = page.get_by_role("row").filter(has_text=name)
    expect(row).to_be_visible()

    return name, row


def test_add_patient(page):
    print("DROPDOWNS:")
    for item in page.locator("select").all():
        print(item.get_attribute("name"))
        print(item.locator("option").all_text_contents())

    name, row = add_test_patient(page)
    assert name in row.inner_text()

    expect(page.get_by_text("Patient added successfully.")).to_be_visible()
    row = page.get_by_role("row").filter(has_text=name)
    expect(row).to_be_visible()
    return name, row


def test_frontend_loads(page):
    expect(page.get_by_role("heading", name="Patient Admissions")).to_be_visible()
    expect(page.get_by_role("heading", name="Patient records")).to_be_visible()
    expect(page.get_by_label("Patient name")).to_be_visible()


def test_add_patient(page):
    print("DROPDOWNS:")

    for item in page.locator("select").all():
        print("Name:", item.get_attribute("name"))
        print("Options:", item.locator("option").all_text_contents())

    name, row = add_test_patient(page)

    expect(row).to_contain_text(name)
    expect(row).to_contain_text("Admitted")


def test_search_patient(page):
    name, row = add_test_patient(page)
    page.get_by_placeholder("Search by patient name...").fill(name)
    expect(page.get_by_role("row").filter(has_text=name)).to_be_visible()
    expect(page.get_by_text("1 patient record(s) found")).to_be_visible()


def test_filter_by_ward(page):
    name, row = add_test_patient(page)

    page.locator(".toolbar select").nth(0).select_option(label="General")

    expect(page.get_by_role("row").filter(has_text=name)).to_be_visible()

    count_text = page.locator("p").filter(
        has_text="patient record(s) found"
    )
    expect(count_text).to_be_visible()


def test_edit_patient(page):
    name, row = add_test_patient(page)
    row.get_by_role("button", name="Edit").click()

    expect(page.get_by_role("heading", name="Edit patient")).to_be_visible()
    page.get_by_label("Patient name").fill(name + " Updated")
    page.get_by_role("button", name="Update patient").click()

    expect(page.get_by_text("Patient details updated.")).to_be_visible()
    expect(page.get_by_role("row").filter(has_text=name + " Updated")).to_be_visible()


def test_discharge_patient(page):
    name, row = add_test_patient(page)
    row.get_by_role("button", name="Discharge").click()

    expect(page.get_by_text("Patient marked as discharged.")).to_be_visible()
    updated_row = page.get_by_role("row").filter(has_text=name)
    expect(updated_row).to_contain_text("Discharged")
    expect(updated_row.get_by_role("button", name="Discharge")).to_have_count(0)


def test_delete_patient(page):
    name, row = add_test_patient(page)

    page.once("dialog", lambda dialog: dialog.accept())
    row.get_by_role("button", name="Delete").click()

    expect(page.get_by_text("Patient deleted.")).to_be_visible()
    expect(page.get_by_role("row").filter(has_text=name)).to_have_count(0)


def test_empty_name_validation(page):
    page.get_by_label("Age").fill("30")
    page.get_by_label("Gender").select_option(label="Male")
    page.locator('select[name="ward"]').select_option(label="General")
    page.get_by_label("Department").select_option(label="Cardiology")
    page.get_by_label("Doctor").select_option(label="Dr. Sharma")
    page.get_by_label("Admission date").fill("2025-01-15")

    page.get_by_role("button", name="Add patient").click()
    expect(page.get_by_text("Patient name is required.")).to_be_visible()


def test_invalid_name_validation(page):
    page.get_by_label("Patient name").fill("Rahul123")
    page.get_by_label("Age").fill("30")
    page.locator('select[name="gender"]').select_option(label="Male")
    page.locator('select[name="ward"]').select_option(label="General")
    page.locator('select[name="department"]').select_option(label="Cardiology")
    page.locator('select[name="doctor"]').select_option(label="Dr. Sharma")
    page.get_by_label("Admission date").fill("2025-01-15")

    page.get_by_role("button", name="Add patient").click()

    expect(page.get_by_text("Name must contain letters and spaces only.")).to_be_visible()

