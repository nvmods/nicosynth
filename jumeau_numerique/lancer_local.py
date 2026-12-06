#!/usr/bin/env python3
"""Serve the local synth on loopback only, then open the browser."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import webbrowser
from threading import Timer
ROOT=Path(__file__).resolve().parent
try:
    server=ThreadingHTTPServer(('127.0.0.1',8765),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
except OSError:
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
url=f'http://127.0.0.1:{server.server_port}/'
print(f'PATCHCORE RC4.2 : {url}\nOuvrir cette adresse avec Chrome ou Edge. Ctrl+C pour arrêter.',flush=True)
Timer(.4,lambda:webbrowser.open(url)).start()
try:server.serve_forever()
except KeyboardInterrupt:pass
finally:server.server_close()
