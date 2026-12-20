#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1.3.15: robot dong ket noi keep-alive khong in traceback dai."""
import contextlib
import io
import socket
import struct
import sys
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robot_server import config, http_api

passed = failed = 0
def ck(name, cond):
    global passed, failed
    if cond: passed += 1; print(f"  PASS {name}")
    else: failed += 1; print(f"  FAIL {name}")

ck('version 1.3.15', config.SERVER_VERSION == '1.3.17')

# handle_error: loi dong ket noi -> 1 dong, khong traceback
srv = http_api.QuietServer(('127.0.0.1', 0), http_api.Handler)
port = srv.server_address[1]
for exc in (ConnectionResetError(10054, 'reset'), BrokenPipeError(),
            ConnectionAbortedError(), TimeoutError()):
    buf = io.StringIO()
    try:
        raise exc
    except Exception:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            srv.handle_error(None, ('192.168.1.18', 55098))
    out = buf.getvalue()
    ck(f'{type(exc).__name__} mot dong gon',
       out.count('\n') == 1 and 'Traceback' not in out and '[NET]' in out)

# loi that van in traceback day du
buf = io.StringIO()
try:
    raise ValueError('loi that')
except Exception:
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        srv.handle_error(None, ('127.0.0.1', 1))
ck('loi that van traceback', 'Traceback' in buf.getvalue())

# that: client RST giua chung, server khong traceback, van phuc vu tiep
threading.Thread(target=srv.serve_forever, daemon=True).start()
buf = io.StringIO()
with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
    for _ in range(3):
        s = socket.create_connection(('127.0.0.1', port))
        s.sendall(b'POST /talk/chunk HTTP/1.1\r\nHost: x\r\n'
                  b'Content-Length: 99999\r\n\r\nabc')
        s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER,
                     struct.pack('ii', 1, 0))  # dong RST ngay
        s.close()
    time.sleep(0.5)
out = buf.getvalue()
ck('RST that khong traceback', 'Traceback' not in out)
ck('RST that log gon [NET]', '[NET]' in out)
try:
    code = urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=5).status
except Exception as e:
    code = getattr(e, 'code', 0)
ck('server van phuc vu sau RST', code in (200, 401, 404))
srv.shutdown()

print(f"test_conn_reset: {passed} PASS, {failed} FAIL")
sys.exit(1 if failed else 0)
