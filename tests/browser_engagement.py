"""End-to-end backend + browser workflow in a fresh synthetic test state."""
import os
from playwright.sync_api import sync_playwright,expect
URL=os.environ.get('NEXA_TEST_URL','http://127.0.0.1:8767')
PWD=os.environ['DEMO_PASSWORD']
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    page=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce')
    failures=[]
    dialogs=[]
    def on_dialog(dialog):
        dialogs.append(dialog.message)
        if 'Cancel this engagement' in dialog.message:dialog.dismiss()
        else:dialog.accept()
    page.on('dialog',on_dialog)
    page.on('pageerror',lambda e:failures.append(str(e)))
    def login(eid):
        page.goto(URL + '/#login')

        roles = {
            'E-1304': 'chief_audit_executive',
            'E-0010': 'junior_auditor',
            'E-0006': 'lead_auditor',
            'E-0005': 'compliance_officer',
            'E-2002': 'executive',
            'E-9000': 'platform_admin'
        }

        page.get_by_label('Role', exact=True).select_option(
            roles.get(eid, 'business_manager')
        )

        page.get_by_label('Employee ID').fill(eid)

        page.get_by_label('Password', exact=True).fill(PWD)

        page.get_by_role(
            'button', name='Sign in', exact=True
        ).click()

        expect(
            page.get_by_role('button', name='Sign out')
        ).to_be_visible()
    def logout():page.get_by_role('button',name='Sign out').click()
    def workspace():
        page.get_by_role('button',name='Engagements',exact=True).click()
        expect(page.get_by_text('Risk-based engagement workspace')).to_be_visible()
    def select():
        page.get_by_role('button',name='Browser smoke vendor audit',exact=False).click()
        expect(page.locator('.eng-detail-head')).to_be_visible()
    login('E-1304');workspace();page.get_by_role('button',name='New engagement').click();expect(page.get_by_text('Draft saved',exact=True)).to_be_visible()
    page.get_by_label('Audit planning topic').fill('Vendor maker checker')
    page.get_by_role('button',name='Suggest plan').click()
    expect(page.get_by_text('Catalog-based recommendation',exact=False)).to_be_visible()
    page.get_by_label('Engagement title').fill('Browser smoke vendor audit')
    page.get_by_label('Objective').fill('Review vendor approvals for segregation of duties.')
    page.get_by_label('Vendor maker-checker',exact=True).check()
    page.get_by_label('Objective').fill('hhhhhhhhhhhhhhhh')
    expect(page.get_by_role('button',name='Create proposal')).to_be_disabled()
    page.get_by_label('Objective').fill('Review vendor approvals for segregation of duties.')
    expect(page.get_by_text('Draft saved',exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_label('Engagement title')).to_have_value('Browser smoke vendor audit')
    expect(page.get_by_label('Objective')).to_have_value('Review vendor approvals for segregation of duties.')
    page.get_by_role('button',name='Create proposal').click()
    expect(page.get_by_text('Engagement proposed. Gate 0 remains pending.')).to_be_visible()
    expect(page.get_by_label('Reason or review note')).to_be_visible()
    page.get_by_label('Reason or review note').fill('hbvg hbhbhh')
    expect(page.get_by_role('button',name='Authorize scope & reserve')).to_be_disabled()
    expect(page.get_by_role('button',name='Cancel engagement')).to_be_disabled()
    page.get_by_label('Reason or review note').fill('Quarterly risk based scope authorization.')
    expect(page.get_by_text('Draft saved',exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_label('Reason or review note')).to_have_value('Quarterly risk based scope authorization.')
    page.get_by_role('button',name='Cancel engagement').click()
    expect(page.locator('.eng-detail-head').get_by_text('Gate 0 pending')).to_be_visible()
    assert any('Cancel this engagement' in d for d in dialogs)
    page.get_by_role('button',name='Authorize scope & reserve').click()
    expect(page.get_by_text('Decision recorded in the activity ledger.')).to_be_visible()
    logout(); login('E-0010');workspace();select()
    # Regression: request draft survives reload; CAE partial approval updates the shared workspace.
    panel=page.get_by_role('region',name='Engagement change requests')
    panel.get_by_text('Request a change',exact=True).click()
    panel.get_by_label('Additional minutes requested').fill('60')
    panel.get_by_role('textbox',name='Reason',exact=True).fill('Additional evidence validation requires audit effort.')
    expect(panel.get_by_text('Draft saved',exact=True)).to_be_visible()
    page.reload()
    expect(page.locator('.eng-detail-head')).to_be_visible()
    panel.get_by_text('Request a change',exact=True).click()
    expect(panel.get_by_text('Draft restored',exact=True)).to_be_visible()
    expect(panel.get_by_role('textbox',name='Reason',exact=True)).to_have_value('Additional evidence validation requires audit effort.')
    panel.get_by_role('button',name='Send to Chief Audit Executive').click()
    expect(panel.get_by_text('A change request is awaiting Chief Audit Executive approval.',exact=False)).to_be_visible()
    logout();login('E-1304');workspace();select()
    panel.get_by_role('textbox',name='Decision reason',exact=True).fill('Approve partial allocation for evidence review.')
    approve=panel.get_by_role('button',name='Approve change',exact=True)
    expect(approve).to_be_disabled()
    minutes=panel.get_by_role('spinbutton',name='Minutes to approve (full or partial)',exact=True)
    minutes.fill('61')
    expect(approve).to_be_disabled()
    minutes.fill('30')
    expect(approve).to_be_enabled()
    panel.get_by_role('button',name='Approve change').click()
    expect(panel.get_by_text('Additional time & budget · partial',exact=False)).to_be_visible()
    logout();login('E-0010');workspace();select()

    page.get_by_label('Run an audit query within scope').fill('Check admin MFA')
    page.get_by_role('button',name='Run query',exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('outside the authorized scope')
    page.get_by_label('Run an audit query within scope').fill('Check vendor maker checker')
    page.get_by_role('button',name='Run query',exact=True).click()
    expect(page.get_by_text('Query matched authorized controls and executed automatically.')).to_be_visible()
    page.get_by_label('Work performed').fill('Validated candidate evidence')
    page.get_by_role('button',name='Log effort').click()
    expect(page.get_by_text('Actual effort recorded independently of report decision.')).to_be_visible()
    page.get_by_label('Reason or review note').fill('All authorized tests complete, submitting report.')
    page.get_by_role('button',name='Submit consolidated report').click()
    expect(page.get_by_text('Decision recorded in the activity ledger.')).to_be_visible()
    logout();login('E-0006');workspace();select()
    page.get_by_label('Reason or review note').fill('Evidence validated against current synthetic policy.')
    page.get_by_role('button',name='Select all policy-backed candidates').click()
    page.get_by_role('button',name='Accept 6 findings & review report').click()
    expect(page.get_by_text('Decision recorded in the activity ledger.')).to_be_visible()
    logout();login('E-1304');workspace();select()
    page.get_by_label('Reason or review note').fill('Independent report review complete, release approved.')
    page.get_by_role('button',name='Release report & open tickets').click()
    expect(page.get_by_text('Decision recorded in the activity ledger.')).to_be_visible()
    expect(page.locator('.eng-detail-head').get_by_text('Report released',exact=True)).to_be_visible()
    logout();login('E-2002');page.get_by_role('button',name='Engagements',exact=True).click();select()
    expect(page.get_by_text('Executive assurance overview')).to_be_visible()
    expect(page.get_by_role('heading',name='Browser smoke vendor audit')).to_be_visible()
    assert page.get_by_role('heading',name='Consolidated report',exact=False).count()==0
    assert page.get_by_role('button',name='Release report & open tickets').count()==0
    def register():
        page.get_by_role('button',name='Findings & remediation',exact=True).click()
        expect(page.get_by_role('heading',name='Finding register')).to_be_visible()
        expect(page.locator('tbody tr').first).to_be_visible()
    logout();login('E-0004');register()
    first=page.locator('tbody tr').first
    tid=first.locator('td small').inner_text()
    first.locator('button').click()
    expect(page.get_by_role('heading',name='Remediation evidence')).to_be_visible()
    maker=page.locator('.evidence dt').filter(has_text='created by').locator('xpath=following-sibling::dd[1]').inner_text()
    correction='E-0004' if maker!='E-0004' else 'E-0008'
    corrected=page.get_by_label('Corrected field: approved by',exact=True)
    expect(corrected).to_be_enabled()
    corrected.fill(correction)
    expect(corrected).to_have_value(correction)
    page.get_by_label('Correction summary').fill('hhhhhhhhhhhhhhhhhhhhhhhh')
    expect(page.get_by_role('button',name='Submit for independent review')).to_be_disabled()
    page.get_by_label('Correction summary').fill('Independent approver assigned and corrective evidence recorded.')
    expect(page.get_by_text('Draft saved',exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_text('Draft restored',exact=True)).to_be_visible()
    expect(corrected).to_have_value(correction)
    expect(page.get_by_label('Correction summary')).to_have_value('Independent approver assigned and corrective evidence recorded.')
    submit_proof=page.get_by_role('button',name='Submit for independent review')
    expect(submit_proof).to_be_enabled()
    submit_proof.click()
    expect(page.get_by_text('A different manager in your department must sign in and witness your correction.')).to_be_visible()
    logout();login('E-0008');register()
    page.locator('tbody tr').filter(has_text=tid).locator('button').click()
    page.get_by_label('Review notes').fill('Correction independently witnessed and approved.')
    page.get_by_role('button',name='Approve',exact=True).click()
    expect(page.get_by_text('Workflow updated successfully.')).to_be_visible()
    logout();login('E-0006');register()
    page.locator('tbody tr').filter(has_text=tid).locator('button').click()
    page.get_by_label('Review notes').fill('Independent validation confirms correction is acceptable.')
    page.get_by_role('button',name='Approve',exact=True).click()
    expect(page.get_by_text('Closed',exact=True)).to_be_visible()
    logout();login('E-0004');register()
    page.locator('tbody tr').filter(has_text='Open').first.locator('button').click()
    page.get_by_role('button',name='Request exception').click()
    page.get_by_label('Exception justification').fill('Time-limited exception pending completion of an independent review.')
    from datetime import date,timedelta
    page.get_by_label('Exception expires').fill((date.today()+timedelta(days=7)).isoformat())
    page.get_by_role('button',name='Submit exception request').click()
    expect(page.locator('.pill').filter(has_text='Exception review')).to_be_visible()
    logout();login('E-0005')
    page.get_by_role('button',name='Exceptions',exact=True).click()
    page.locator('tbody tr').first.locator('button').click()
    page.get_by_label('Review notes').fill('Temporary exception reviewed; expiry recorded.')
    page.get_by_role('button',name='Approve',exact=True).click()
    expect(page.locator('tbody').get_by_text('Approved',exact=True)).to_be_visible()
    assert not failures,failures
    browser.close()
    print('Browser workflow passed: CAE → Junior query → time → Lead → CAE release → Executive → Manager → Witness → Lead closure → Compliance exception.')
