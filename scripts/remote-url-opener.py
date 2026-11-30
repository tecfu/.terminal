#!/usr/bin/env python3
"""Local URL-opener listener for pi-over-ssh.

Runs on the machine with the browser. Remote hosts forward a port here
(ssh RemoteForward); their `pi-open` helper POSTs the URL it wants opened.
Opens with xdg-open, replies 204. Binds 127.0.0.1 only.
"""
import glob
import http.server
import os
import subprocess
import urllib.parse

PORT = 15147

# Absolute on purpose: `xdg-open` on $PATH is ~/.local/bin/xdg-open, the ssh
# tunnel shim, which POSTs back to this very port - resolving it by name turned
# every tunnelled URL into an xdg-open/opener loop instead of a browser.
XDG_OPEN = "/usr/bin/xdg-open"


def desktop_env():
    """Environment for the browser launch: the unit runs outside the session."""
    env = dict(os.environ)

    # BROWSER (profile-env-public.sh) points at pi-open.sh, which posts back to
    # this port; a generic-mode xdg-open that re-runs $BROWSER would loop.
    env.pop("BROWSER", None)

    # A systemd --user unit inherits no DISPLAY, so xdg-open finds no desktop to
    # hand the URL to and only offers terminal browsers ("no method available
    # for opening ...", exit 3), which is why a click opened nothing. Borrow the
    # running X server's display when the unit was not given one.
    if not env.get("DISPLAY") and not env.get("WAYLAND_DISPLAY"):
        sockets = sorted(glob.glob("/tmp/.X11-unix/X*"))
        if sockets:
            env["DISPLAY"] = ":" + os.path.basename(sockets[0])[1:]
    return env


def open_url(url, env=None):
    """Open one URL in the desktop's default browser."""
    if not url:
        return False
    try:
        subprocess.Popen([XDG_OPEN, url], env=env or desktop_env(),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True


class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path.startswith("/open"):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            url = (qs.get("url") or [""])[0]
            open_url(url)
            self.send_response(204)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    http.server.HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
