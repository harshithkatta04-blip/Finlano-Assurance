
"""Run only with a disposable database.

Covers the public experience, role navigation,
interactive dashboards and responsive layout.
"""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


URL = os.getenv(
    'NEXA_TEST_URL',
    'http://127.0.0.1:8768'
)

PWD = os.environ['DEMO_PASSWORD']

OUT = Path(
    os.getenv(
        'DESIGN_QA_DIR',
        '/tmp/nexapay-design-qa'
    )
)

OUT.mkdir(exist_ok=True, parents=True)


ROLES = {
    'E-1304': 'chief_audit_executive',
    'E-0010': 'junior_auditor',
    'E-0006': 'lead_auditor',
    'E-0005': 'compliance_officer',
    'E-2002': 'executive',
    'E-9000': 'platform_admin',
    'E-0004': 'business_manager'
}


with sync_playwright() as p:

    browser = p.chromium.launch(
        executable_path=os.getenv('CHROMIUM_PATH') or None,
        args=[
            '--no-sandbox',
            '--disable-dev-shm-usage',
            '--enable-webgl',
            '--use-angle=swiftshader',
            '--enable-unsafe-swiftshader'
        ]
    )

    page = browser.new_page(
        viewport={'width': 1440, 'height': 960},
        device_scale_factor=1,
        reduced_motion='reduce'
    )

    errors = []

    page.on(
        'pageerror',
        lambda e: errors.append(str(e))
    )

    def check_width():

        assert page.evaluate(
            'document.documentElement.scrollWidth <= innerWidth+2'
        ), 'Horizontal overflow at ' + page.url

    def capture(name):

        check_width()

        page.screenshot(
            path=str(OUT / (name + '.png')),
            full_page=False
        )

    def login(employee_id):

        page.get_by_label(
            'Role',
            exact=True
        ).select_option(
            ROLES.get(employee_id, 'business_manager')
        )

        page.get_by_label(
            'Employee ID'
        ).fill(employee_id)

        page.get_by_label(
            'Password',
            exact=True
        ).fill(PWD)

        page.get_by_role(
            'button',
            name='Sign in',
            exact=True
        ).click()

    # --------------------------------------------------
    # Landing page
    # --------------------------------------------------

    page.goto(URL)

    expect(
        page.get_by_role(
            'heading',
            name='A clearer view of every risk.'
        )
    ).to_be_visible()

    expect(
        page.locator('.scene-canvas canvas')
    ).to_be_attached()

    page.wait_for_timeout(800)

    capture('01-landing')

    # --------------------------------------------------
    # Login page
    # --------------------------------------------------

    page.get_by_role(
        'button',
        name='Enter workspace'
    ).first.click()

    expect(
        page.get_by_role(
            'heading',
            name='Enter your workspace.'
        )
    ).to_be_visible()

    expect(
        page.get_by_label('Employee ID')
    ).to_be_visible()

    expect(
        page.get_by_label('Role', exact=True)
    ).to_be_visible()

    page.wait_for_timeout(400)

    capture('02-login')

    # Ensure account information is not exposed publicly

    assert 'Demo role directory' not in page.locator(
        'body'
    ).inner_text()

    assert 'E-0010' not in page.locator(
        'body'
    ).inner_text()

    assert 'password generated' not in page.locator(
        'body'
    ).inner_text()

    expect(
        page.get_by_label('Employee ID')
    ).to_have_value('')

    # --------------------------------------------------
    # Role-based dashboards
    # --------------------------------------------------

    dashboard_cases = [
        (
            'E-1304',
            'Audit command center',
            '03-cae'
        ),
        (
            'E-0010',
            'Your audit workspace',
            '04-junior'
        ),
        (
            'E-0006',
            'Independent review workspace',
            '05-lead'
        ),
        (
            'E-0005',
            'Compliance & governance',
            '06-compliance'
        ),
        (
            'E-0004',
            'Remediation workspace',
            '07-manager'
        ),
        (
            'E-2002',
            'Executive assurance overview',
            '08-executive'
        )
    ]

    for employee_id, heading, screenshot in dashboard_cases:

        login(employee_id)

        expect(
            page.get_by_role(
                'heading',
                name=heading,
                exact=True
            )
        ).to_be_visible()

        capture(screenshot)

        # ----------------------------------------------
        # Chief Audit Executive dashboard
        # ----------------------------------------------

        if employee_id == 'E-1304':

            page.locator(
                '.metric-link'
            ).filter(
                has_text='Pending decisions'
            ).click()

            expect(
                page.get_by_label(
                    'Filter engagement status'
                )
            ).to_have_value('decisions')

            page.get_by_role(
                'button',
                name='Overview',
                exact=True
            ).click()

            page.get_by_role(
                'button',
                name='Vendor approvals Segregation of duties',
                exact=False
            ).click()

            expect(
                page.get_by_label(
                    'Audit planning topic'
                )
            ).to_have_value('Vendor maker checker')

            page.get_by_role(
                'button',
                name='Close plan'
            ).click()

            page.get_by_role(
                'button',
                name='Overview',
                exact=True
            ).click()

        # ----------------------------------------------
        # Junior Auditor Copilot
        # ----------------------------------------------

        if employee_id == 'E-0010':

            page.get_by_role(
                'button',
                name='Find a page'
            ).click()

            page.get_by_label(
                'Search workspace pages'
            ).fill('copilot')

            page.get_by_role(
                'button',
                name='Audit Copilot',
                exact=True
            ).last.click()

            expect(
                page.get_by_text(
                    'What would you like to investigate?'
                )
            ).to_be_visible()

            capture('09-copilot')

            page.get_by_role(
                'button',
                name='Expired SOC 2',
                exact=False
            ).last.click()

            expect(
                page.get_by_label('Audit query')
            ).to_have_value('Check expired SOC 2')

            page.get_by_role(
                'button',
                name='Investigate',
                exact=True
            ).click()

            expect(
                page.get_by_text(
                    'Policy-backed findings',
                    exact=True
                )
            ).to_be_visible()

            page.get_by_role(
                'button',
                name='Policy library',
                exact=True
            ).click()

            expect(
                page.get_by_text(
                    'Version-controlled synthetic corporate policy documents'
                )
            ).to_be_visible()

            capture('10-policies')

        # ----------------------------------------------
        # Executive role restriction
        # ----------------------------------------------

        if employee_id == 'E-2002':

            assert page.get_by_role(
                'button',
                name='Findings & remediation',
                exact=True
            ).count() == 0

        # Logout after each role

        page.get_by_role(
            'button',
            name='Sign out'
        ).click()

        expect(
            page.get_by_label('Employee ID')
        ).to_be_visible()

    # --------------------------------------------------
    # Responsive mobile landing page
    # --------------------------------------------------

    page.set_viewport_size({
        'width': 390,
        'height': 844
    })

    page.goto(URL)

    expect(
        page.get_by_role(
            'heading',
            name='A clearer view of every risk.'
        )
    ).to_be_visible()

    expect(
        page.locator('.scene-canvas canvas')
    ).to_be_attached()

    page.wait_for_timeout(300)

    capture('11-mobile-landing')

    # --------------------------------------------------
    # Responsive mobile login
    # --------------------------------------------------

    page.get_by_role(
        'button',
        name='Enter workspace'
    ).first.click()

    expect(
        page.get_by_label('Employee ID')
    ).to_be_visible()

    capture('12-mobile-login')

    login('E-0010')

    expect(
        page.get_by_role(
            'heading',
            name='Your audit workspace'
        )
    ).to_be_visible()

    capture('13-mobile-dashboard')

    # --------------------------------------------------
    # Mobile navigation
    # --------------------------------------------------

    page.get_by_role(
        'button',
        name='Toggle menu'
    ).click()

    expect(
        page.get_by_role(
            'button',
            name='Engagements',
            exact=True
        )
    ).to_be_visible()

    page.get_by_role(
        'button',
        name='Engagements',
        exact=True
    ).click()

    expect(
        page.get_by_text(
            'Risk-based engagement workspace'
        )
    ).to_be_visible()

    capture('14-mobile-engagements')

    # --------------------------------------------------
    # Final validation
    # --------------------------------------------------

    assert not errors, errors

    browser.close()

    print(
        'Design smoke passed: landing, login, '
        'six role dashboards, Copilot, policy library, '
        'mobile navigation and overflow checks.'
    )
