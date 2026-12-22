"""Run the site on this computer:  python app.py   (then open http://127.0.0.1:5000)

Only the Python standard library is needed. The search itself runs in the browser.
"""
import functools
import os
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PUBLIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    # fixed types: some Windows registries report .js as text/plain
    SimpleHTTPRequestHandler.extensions_map.update({".js": "text/javascript", ".css": "text/css"})
    handler = functools.partial(SimpleHTTPRequestHandler, directory=PUBLIC)
    url = f"http://127.0.0.1:{port}"
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"Open {url}  (Ctrl+C to stop)")
        threading.Timer(0.8, webbrowser.open, [url]).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
