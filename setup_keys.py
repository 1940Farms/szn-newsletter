"""One-time setup. Stores the Zoho and Buffer keys as private GitHub secrets.
Nothing you type is shown, saved to a file or sent anywhere except Zoho, Buffer and GitHub."""
import getpass, json, subprocess, sys, urllib.parse, urllib.request

REPO = "1940Farms/szn-newsletter"


def post(url, data, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "szn-newsletter-setup", **(headers or {})})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}"}


def ask(label):
    v = getpass.getpass(label + " (paste, then press Return; it stays hidden): ").strip()
    if not v:
        sys.exit("Nothing entered. Run it again when you have it.")
    return v


def store(name, value):
    r = subprocess.run(["gh", "secret", "set", name, "--repo", REPO], input=value, text=True, capture_output=True)
    if r.returncode:
        sys.exit(f"GitHub did not store {name}: {r.stderr.strip()}")


print("Step 1 of 2: Buffer")
key = ask("Buffer API key")
r = post("https://api.buffer.com", json.dumps({"query": "{ account { id } }"}).encode(),
         {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
if r.get("errors") or r.get("error"):
    print("Buffer's check gave an error, saving the key anyway:", r.get("error") or r["errors"][0].get("message"))
store("BUFFER_API_KEY", key)
print("Buffer key stored.\n\nStep 2 of 2: Zoho")
cid, secret, code = ask("Zoho Client ID"), ask("Zoho Client Secret"), ask("Zoho generated code")
r = post("https://accounts.zoho.com/oauth/v2/token", urllib.parse.urlencode(
    {"client_id": cid, "client_secret": secret, "code": code, "grant_type": "authorization_code"}).encode())
if not r.get("refresh_token"):
    sys.exit(f"Zoho said: {r.get('error', 'no lasting key returned')}. The code may have expired. Generate a new one and run this again.")
for n, v in (("ZOHO_CLIENT_ID", cid), ("ZOHO_CLIENT_SECRET", secret), ("ZOHO_REFRESH_TOKEN", r["refresh_token"])):
    store(n, v)
print("\nDone. Everything is stored privately in GitHub.")
