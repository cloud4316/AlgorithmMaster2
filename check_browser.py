"""Smoke test for a local, disposable demo installation with Playwright."""
import os
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

url = 'http://127.0.0.1:8000'
for attempt in range(90):
    try:
        with urlopen(url + '/ml/', timeout=3) as response:
            if response.status == 200:
                break
    except OSError:
        time.sleep(2)
else:
    raise RuntimeError('Demo server did not start')

with sync_playwright() as pw:
    options = {'channel': 'msedge'} if os.name == 'nt' else {'executable_path': os.environ.get('CHROMIUM', '/usr/bin/chromium')}
    browser = pw.chromium.launch(**options)
    page = browser.new_page()
    page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(url + '/') else r.abort())
    page.goto(url + '/ml/')
    page.locator('[name=full_name]').first.fill('teacher_demo')
    page.locator('[name=password]').first.fill('DemoStudy2!')
    with page.expect_navigation():
        page.locator('[name=password]').first.press('Enter')
    assert page.goto(url + '/ml/').status == 200
    expect(page.locator('select[name=model] option')).to_have_count(6)
    page.select_option('select[name=model]', '4')
    page.click('button[value=load]')
    expect(page.locator('tr.active')).to_contain_text('Градиентный бустинг')
    page.get_by_text('Рассчитать', exact=True).click()
    expect(page.locator('main strong').first).to_be_visible()
    with page.expect_download() as download:
        page.click('a[href="?get=csv"]')
    page.set_input_files('input[name=csv]', {'name':'data.csv','mimeType':'text/csv','buffer':download.value.path().read_bytes()})
    page.click('button[value=train]', timeout=180000)
    expect(page.locator('main')).to_contain_text('Новый эксперимент', timeout=180000)
    page.click('button[value=reset]')
    expect(page.locator('main')).to_contain_text('Контрольный эксперимент')
    page.get_by_text('Журнал', exact=True).click()
    expect(page).to_have_url(url + '/teacher/gradebook/')
    expect(page.locator('body')).to_contain_text('Прогноз')
    print(browser.version, 'OK: login, model, forecast, CSV, training, reset, gradebook')
    browser.close()
