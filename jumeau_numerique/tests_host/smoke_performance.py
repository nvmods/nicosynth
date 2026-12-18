"""Run with Playwright and installed Chromium. No hardware needed."""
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
        page.locator('#perfMode').select_option('riff')
        page.locator('#perfPlay').click()
        page.wait_for_function("document.querySelector('#perfStatus').textContent.startsWith('Pas ')")
        page.locator('#perfStop').click()
        page.wait_for_function("document.querySelector('#perfStatus').textContent==='Arrêté'")
        page.locator('#perfMode').select_option('sequence')
        page.locator('#perfSteps select').first.select_option('7')
        page.locator('#perfSave').click()
        page.locator('#perfSteps select').first.select_option('3')
        page.locator('#perfLoad').click()
        assert page.locator('#perfSteps select').first.input_value()=='7'
        page.locator('#perfMode').select_option('direct')
        page.locator('#midiPanic').click()
        assert not errors,errors
        print('Performance: lecture, arrêt, pas, rappel preset, mode direct : OK')
        browser.close()
finally:
    server.shutdown();server.server_close()
