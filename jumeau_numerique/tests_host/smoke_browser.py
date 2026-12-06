"""Optional Chromium/Playwright smoke test (real WebAudio, no PCB required)."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import os, shutil
root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM',shutil.which('chromium')),headless=True,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        page=browser.new_page(viewport={'width':1500,'height':1000})
        errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}')
        assert page.locator('#modelSelect').input_value()=='strict'
        assert page.locator('[data-source]').count()==36
        assert page.locator('[data-dest]').count()==57
        page.locator('#audioStart').click()
        page.wait_for_function("document.querySelector('#audioState').textContent==='AUDIO ACTIF'",timeout=10000)
        page.wait_for_function("document.querySelector('[data-cv-out=\"0\"]').textContent.includes('nominal')",timeout=10000)
        page.locator('[data-source="Lfo1"]').click()
        page.locator('[data-dest="VcfCutoffMod"]').click()
        assert page.locator('[data-dest="VcfCutoffMod"]').evaluate("e=>e.classList.contains('connected')")
        page.locator('#modelSelect').select_option('intended');page.locator('#modelSelect').select_option('strict')
        page.wait_for_timeout(500)
        assert not errors,errors
        print('Chromium WebAudio : démarrage, 36/57 jacks, CV, patch, bascule modèle : OK')
        browser.close()
finally:
    server.shutdown();server.server_close()
