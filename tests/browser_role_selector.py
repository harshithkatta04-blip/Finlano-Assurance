"""Verify role selection and prevent unauthorized role access."""

import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.getenv('CHROMIUM_PATH') or None,
        args=[
            '--no-sandbox',
            '--disable-dev-shm-usage',
            '--use-angle=swiftshader',
            '--enable-unsafe-swiftshader'
        ]
    )

    page = browser.new_page(
        viewport={'width': 1440, 'height': 900},
        reduced_motion='reduce'
    )

    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))

    page.goto(os.environ['NEXA_TEST_URL'] + '/#login')

    role = page.get_by_label('Role', exact=True)

    expect(role).to_be_visible()
    expect(role).to_have_value('')

    expect(
        page.get_by_role('button', name='Sign in', exact=True)
    ).to_be_disabled()

    assert role.locator(
        'option[value="business_manager"]'
    ).count() == 1

    assert 'E-0010' not in page.locator('body').inner_text()

    # Verify that selecting an unauthorized role is rejected.
    role.select_option('platform_admin')

    page.get_by_label('Employee ID').fill('E-0010')

    page.get_by_label('Password', exact=True).fill(
        os.environ['DEMO_PASSWORD']
    )

    page.get_by_role(
        'button', name='Sign in', exact=True
    ).click()

    expect(
        page.get_by_role('alert')
    ).to_contain_text('Invalid credentials or selected role.')

    expect(
        page.get_by_role('button', name='Sign out')
    ).to_have_count(0)

    # Verify that the correct role permits access.
    role.select_option('junior_auditor')

    expect(page.get_by_role('alert')).to_have_count(0)

    page.get_by_role(
        'button', name='Sign in', exact=True
    ).click()

    expect(
        page.get_by_role('heading', name='Your audit workspace')
    ).to_be_visible()

    expect(
        page.get_by_role('button', name='Operations', exact=True)
    ).to_have_count(0)

    # Verify logout and mobile login.
    page.get_by_role('button', name='Sign out').click()

    expect(role).to_have_value('')

    page.set_viewport_size({'width': 390, 'height': 844})

    expect(role).to_be_visible()

    assert page.evaluate(
        'document.documentElement.scrollWidth <= innerWidth+2'
    )

    role.select_option('platform_admin')

    page.get_by_label('Employee ID').fill('E-9000')

    page.get_by_label('Password', exact=True).fill(
        os.environ['DEMO_PASSWORD']
    )

    page.get_by_role(
        'button', name='Sign in', exact=True
    ).click()

    expect(
        page.get_by_role('heading', name='Platform reliability')
    ).to_be_visible()

    assert not errors, errors

    print(
        'Role selector: required selection, mismatch denied, '
        'role destinations, responsive layout and logout passed.'
    )

    browser.close()