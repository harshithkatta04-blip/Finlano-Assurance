import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.getenv('CHROMIUM_PATH') or None,
        args=['--no-sandbox', '--disable-dev-shm-usage']
    )

    page = browser.new_page(
        viewport={'width': 1440, 'height': 1000}
    )

    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))

    page.goto(os.environ['NEXA_TEST_URL'] + '/#login')

    page.get_by_label('Role', exact=True).select_option(
        'platform_admin'
    )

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

    expect(
        page.get_by_role('heading', name='State database')
    ).to_be_visible()

    expect(
        page.get_by_role('heading', name='Audit worker')
    ).to_be_visible()

    expect(
        page.get_by_role('button', name='Engagements', exact=True)
    ).to_have_count(0)

    expect(
        page.get_by_role(
            'button', name='Findings & remediation', exact=True
        )
    ).to_have_count(0)

    expect(
        page.get_by_text('Healthy', exact=True)
    ).to_have_count(3, timeout=15000)

    page.reload()

    expect(
        page.get_by_role('heading', name='Platform reliability')
    ).to_be_visible()

    page.get_by_role('button', name='Sign out').click()

    expect(
        page.get_by_role('button', name='Sign in', exact=True)
    ).to_be_visible()

    assert not errors, errors

    print(
        'Operations browser: role isolation, live signals, '
        'reload and logout passed.'
    )

    browser.close()