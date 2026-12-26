
"""Test interrupted draft requests without modifying the real user database."""

import os

from playwright.sync_api import sync_playwright, expect


URL = os.environ.get(
    'NEXA_TEST_URL',
    'http://127.0.0.1:8789'
)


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
        viewport={'width': 1440, 'height': 1000},
        reduced_motion='reduce'
    )

    errors = []

    page.on(
        'pageerror',
        lambda e: errors.append(str(e))
    )

    # Authentication

    page.goto(URL + '/#login')

    page.get_by_label(
        'Role',
        exact=True
    ).select_option('chief_audit_executive')

    page.get_by_label(
        'Employee ID'
    ).fill('E-1304')

    page.get_by_label(
        'Password',
        exact=True
    ).fill(os.environ['DEMO_PASSWORD'])

    page.get_by_role(
        'button',
        name='Sign in',
        exact=True
    ).click()

    expect(
        page.get_by_role('button', name='Sign out')
    ).to_be_visible()

    # Simulate an interrupted draft loading request

    page.route(
        '**/api/drafts/plan',
        lambda route: route.abort()
        if route.request.method == 'GET'
        else route.continue_(),
        times=1
    )

    page.get_by_role(
        'button',
        name='Engagements',
        exact=True
    ).click()

    expect(
        page.get_by_text(
            'Draft unavailable — retry loading before editing'
        )
    ).to_be_visible()

    expect(
        page.get_by_role('button', name='New engagement')
    ).to_be_disabled()

    # Recover draft loading

    page.get_by_role(
        'button',
        name='Retry load'
    ).click()

    expect(
        page.get_by_role('button', name='New engagement')
    ).to_be_enabled()

    page.get_by_role(
        'button',
        name='New engagement'
    ).click()

    page.get_by_label(
        'Engagement title'
    ).fill('Draft recovery vendor audit')

    expect(
        page.get_by_text('Draft saved', exact=True)
    ).to_be_visible()

    # Simulate an interrupted draft save request

    page.route(
        '**/api/drafts/plan',
        lambda route: route.abort()
        if route.request.method == 'PUT'
        else route.continue_(),
        times=1
    )

    page.get_by_label(
        'Objective'
    ).fill('Verify vendor control evidence recovery.')

    expect(
        page.get_by_text(
            'Draft not saved — retry before leaving'
        )
    ).to_be_visible()

    # Recover the interrupted save

    page.get_by_role(
        'button',
        name='Retry save'
    ).click()

    expect(
        page.get_by_text('Draft saved', exact=True)
    ).to_be_visible()

    # Verify persistence after browser reload

    page.reload()

    expect(
        page.get_by_label('Objective')
    ).to_have_value(
        'Verify vendor control evidence recovery.'
    )

    # Clean up disposable test draft

    assert page.request.delete(
        URL + '/api/drafts/plan',
        headers={'X-Finlano': '1'}
    ).ok

    page.get_by_role(
        'button',
        name='Sign out'
    ).click()

    assert not errors, errors

    browser.close()

    print(
        'Browser recovery passed: interrupted load; '
        'edit disabled; retry load; interrupted save; '
        'retry save; reload restoration.'
    )
