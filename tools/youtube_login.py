"""Once, on your own computer: python youtube_login.py
It asks for the client id and the client secret of your Google project (type "Desktop app"), opens your browser, you say yes to your own channel, and it shows the refresh token.
Put all three in GitHub under Settings > Secrets and variables > Actions, as YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN. Never put them in a chat, on the forum or in a file here."""
import http.server, json, secrets, urllib.parse, urllib.request, webbrowser
cid, sec = input("Client ID: ").strip(), input("Client secret: ").strip(); got = {}; state = secrets.token_urlsafe(16)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
        if q.get("state") == state: got.update(q)
        self.send_response(200); self.end_headers(); self.wfile.write(b"Done. You can close this window.")
    def log_message(self, *a): pass
srv = http.server.HTTPServer(("127.0.0.1", 0), H); back = f"http://127.0.0.1:{srv.server_port}"
webbrowser.open("https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({"client_id": cid, "redirect_uri": back, "response_type": "code", "scope": "https://www.googleapis.com/auth/youtube.upload", "access_type": "offline", "prompt": "consent", "state": state}))
print("Your browser opens. Choose your channel and say yes.")
while "code" not in got and "error" not in got: srv.handle_request()
if "error" in got: raise SystemExit("Google said: " + got["error"])
a = json.loads(urllib.request.urlopen("https://oauth2.googleapis.com/token", urllib.parse.urlencode({"code": got["code"], "client_id": cid, "client_secret": sec, "redirect_uri": back, "grant_type": "authorization_code"}).encode()).read())
print("\nYT_REFRESH_TOKEN:\n" + a["refresh_token"])
