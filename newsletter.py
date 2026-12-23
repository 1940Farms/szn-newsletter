"""SZN Roundup: builds and sends the Tuesday/Friday email from content that is already live.

  python newsletter.py build            pick content, write site/issues/<date>.html
  python newsletter.py zoho --mode draft|send   create the campaign (and send it)
  python newsletter.py save             commit the built issue
  python newsletter.py discover         list the Zoho lists, segments and topics

Nothing is sent unless every check passes. A send is recorded in history.json before
it is made, so one issue can never go out twice.
"""
import argparse, datetime as dt, html, io, json, os, re, subprocess, sys, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
import requests
from PIL import Image
import template

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://www.sznspiceco.com"
CFG = json.load(open(os.path.join(ROOT, "config.json")))
HISTORY = os.path.join(ROOT, "history.json")
CURRENT = os.path.join(ROOT, "current.json")
UA = {"User-Agent": "Mozilla/5.0 (newsletter builder)"}
TZ = ZoneInfo("America/Toronto")
HOLIDAY = re.compile(r"christmas|holiday|turkey|stuffing|thanksgiving|stocking|gingerbread|new year", re.I)


class Stop(Exception):
    """A check failed. Do not send."""


def now():
    return dt.datetime.now(TZ)


def get(url, **kw):
    for i in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=30, **kw)
            if r.status_code < 500:
                return r
        except requests.RequestException:
            pass
        time.sleep(3 * (i + 1))
    raise Stop(f"Could not load {url}")


def load(path):
    with open(path) as f:
        return json.load(f)


def save(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")


def clean(t):
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).replace("\u200b", "")
    t = re.sub(r"\s*[\u2013\u2014]\s*", ", ", t)
    return re.sub(r"\s+", " ", t).strip()


def words(t):
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", t)} - {"and", "with", "the", "szn"}


def similar(a, b):
    a, b = words(a), words(b)
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= 0.6


def in_holidays(d):
    return (d.month, d.day) >= (11, 20) and (d.month, d.day) <= (12, 26)


# ---------- website ----------
def products():
    page = get(SITE + "/categories/shop").text
    out = {}
    for m in re.finditer(r'<a\s+href="(/products/[\w-]+)".{0,500}?<img\s+src="([^"]+)"\s+alt="([^"]+)"', page, re.S):
        name = clean(m.group(3))
        if re.search(r"gift set|pack", name, re.I):
            continue
        short = re.sub(r"\s+(Seasoning|Burger Binder|SZN.ing)$", "", name)
        out.setdefault(m.group(1), {"name": html.escape(short), "url": SITE + m.group(1), "img": m.group(2)})
    if len(out) < 5:
        raise Stop("The shop page layout changed: too few products found")
    return out


def recipe_list():
    xml = get(SITE + "/sitemap.xml").text
    found = re.findall(r"<loc>\s*(" + re.escape(SITE) + r"/blog/[\w-]+)\s*</loc>\s*(?:<lastmod>\s*([\d-]+))?", xml)
    if not found:
        raise Stop("No recipes found in the sitemap")
    return found


def read_recipe(url, prods):
    r = get(url)
    if r.status_code != 200:
        return None
    page = r.text
    title = re.search(r'property="og:title" content="([^"]+)"', page)
    desc = re.search(r'<meta name="description" content="([^"]+)"', page)
    cover = re.search(r"https://[^\"' ]+/blog-images/cover-image-\d+\.\w+", page)
    serves = re.search(r"<p[^>]*>\s*(?:<b>)?\s*Serves:?\s*(.*?)</p>", page, re.S)
    cook = re.search(r"<p[^>]*>\s*(?:<b>)?\s*Cook Time:?\s*(.*?)</p>", page, re.S | re.I)
    if not (title and cover and serves):
        return None
    start = serves.start()
    before = [clean(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", page[max(0, start - 6000):start], re.S)]
    before = [x for x in before if len(x) > 40 and not x.lower().startswith("watch on")]
    blurb = before[-1] if before else (clean(desc.group(1)) if desc else "")
    if len(blurb) > 260:
        keep = ""
        for s in re.split(r"(?<=[.!?])\s+", blurb):
            if len(keep) + len(s) > 240:
                break
            keep = (keep + " " + s).strip()
        blurb = keep or (clean(desc.group(1)) if desc else "")
    end = page.find("Check product packaging", start)
    article = page[start:end if end > 0 else start + 30000]
    used = []
    for path in re.findall(r'href="(?:' + re.escape(SITE) + r')?(/products/[\w-]+)"', article):
        if path in prods and path not in used:
            used.append(path)
    if not blurb or not used:
        return None
    return {"url": url, "title": clean(title.group(1)), "img": cover.group(0), "blurb": blurb,
            "desc": clean(desc.group(1)) if desc else blurb,
            "cook": clean(cook.group(1)) if cook else "", "products": [prods[x] for x in used[:2]]}


# ---------- Instagram, through Buffer ----------
QUERY = """query($after: String) { posts(first: 50, after: $after, input: {organizationId: "%s",
 filter: {status: [sent], channelIds: ["%s"]}, sort: [{field: dueAt, direction: desc}]}) {
 pageInfo { hasNextPage endCursor }
 edges { node { id text sentAt dueAt externalLink assets { type thumbnail source } } } } }"""


def buffer_posts():
    fixture = os.environ.get("BUFFER_FIXTURE")
    if fixture:
        return load(fixture)
    key = os.environ.get("BUFFER_API_KEY")
    if not key:
        raise Stop("BUFFER_API_KEY is not set")
    r = requests.post("https://api.buffer.com", timeout=30, headers={"Authorization": "Bearer " + key},
                      json={"query": QUERY % (CFG["buffer_org"], CFG["buffer_instagram_channel"]), "variables": {}})
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if r.status_code != 200 or data.get("errors"):
        msg = "; ".join(e.get("message", "") for e in data.get("errors", []))[:300]
        raise Stop(f"Buffer refused the request ({r.status_code}): {msg}")
    return [e["node"] for e in data["data"]["posts"]["edges"]]


def pick_posts(history, today):
    used = set() if os.environ.get("BUFFER_FIXTURE") else {x for h in history["issues"] for x in h["posts"]}
    out = []
    for p in sorted(buffer_posts(), key=lambda x: x.get("sentAt") or x.get("dueAt") or "", reverse=True):
        m = re.match(r"\s*FULL RECIPES? BELOW\W*(.+)", p.get("text") or "", re.I)
        link = p.get("externalLink") or ""
        code = re.search(r"instagram\.com/(?:[\w.]+/)?(?:p|reel|tv)/([\w-]+)", link)
        when = dt.datetime.fromisoformat((p.get("sentAt") or p["dueAt"]).replace("Z", "+00:00")).astimezone(TZ)
        age = (today - when.date()).days
        sample = bool(os.environ.get("BUFFER_FIXTURE"))
        if not (m and code and p.get("assets")) or code.group(1) in used or (age > CFG["max_post_age_days"] and not sample):
            continue
        title = re.sub(r"[^\w\s&'\u2019,\-]", "", m.group(1)).replace("_", "").strip(" -,")
        title = re.sub(r"\s+", " ", title)
        if HOLIDAY.search(title) and not in_holidays(today) and not sample:
            continue
        if any(similar(title, q["title"]) for q in out):
            continue
        video = str(p["assets"][0].get("type", "")).lower() == "video"
        out.append({"code": code.group(1), "link": link, "title": title, "age": age, "video": video,
                    "thumb": p["assets"][0].get("thumbnail") or p["assets"][0].get("source")})
        if len(out) == 3:
            return out
    raise Stop(f"Only {len(out)} unused live recipe posts found, 3 are needed")


# ---------- build ----------
def save_cover(post, date):
    r = get(post["thumb"])
    if r.status_code != 200:
        raise Stop(f"Cover photo did not load for {post['title']}")
    im = Image.open(io.BytesIO(r.content)).convert("RGB")
    if im.width < 300:
        raise Stop(f"Cover photo is too small for {post['title']}")
    im.thumbnail((720, 1280))
    rel = f"img/{date}-{post['code']}.jpg"
    os.makedirs(os.path.join(ROOT, "site", "img"), exist_ok=True)
    im.save(os.path.join(ROOT, "site", rel), quality=82, optimize=True)
    return rel


def render(issue):
    """Same post-processing as build_roundup.main, returning the compact HTML."""
    out = template.build(issue)
    tok = r"(?:&rarr;|[A-Za-z0-9.,'\u2019@!?\-]+)"
    i = out.index("<body")
    out = out[:i] + re.sub(tok + r"(?:&nbsp;" + tok + r")+",
                           lambda m: '<span style="white-space:nowrap;">' + m.group(0).replace("&nbsp;", " ") + "</span>", out[i:])
    out = re.sub(r"<!--.*?-->", "", out, flags=re.S)
    return re.sub(r"\n\s*", "\n", out)


def layout_problems(path):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "layout_check.py"), path], capture_output=True, text=True, timeout=120)
    if r.returncode == 4:
        raise Stop("The email does not display properly: " + r.stdout.strip())
    if r.returncode not in (0, 3):
        raise Stop("Layout check crashed: " + r.stderr[-300:])
    return r.stdout.strip() if r.returncode == 3 else ""


def build(date):
    history = load(HISTORY)
    prods = products()
    posts = pick_posts(history, date)
    for p in posts:
        p["file"] = save_cover(p, date)
    done = [h["recipe"] for h in history["issues"]]
    live = recipe_list()
    fresh = sorted((x for x in live if x[0] not in done), key=lambda x: x[1], reverse=True)
    # When every recipe has been featured, start again from the one used longest ago.
    again = sorted((x for x in live if x[0] in done), key=lambda x: max(i for i, u in enumerate(done) if u == x[0]))
    base = os.environ.get("PREVIEW_BASE") or CFG["pages_url"]
    note, tried = "", 0
    os.makedirs(os.path.join(ROOT, "site", "issues"), exist_ok=True)
    path = os.path.join(ROOT, "site", "issues", f"{date}.html")
    for url, _ in fresh + again:
        slug = url.rsplit("/", 1)[1].replace("-", " ")
        if (HOLIDAY.search(slug) or "leftover" in slug) and not in_holidays(date):
            continue
        if any(similar(slug, p["title"]) for p in posts):
            continue
        rec = read_recipe(url, prods)
        if not rec or get(rec["img"]).status_code != 200:
            continue
        cook = re.match(r"(?:about )?(\d+)\s*(min|minutes|hour|hours)\b", rec["cook"], re.I)
        subject = rec["title"] + (f" in {cook.group(1)} {cook.group(2).lower()}" if cook and "+" not in rec["cook"] else "")
        subject = re.sub(r" min$", " minutes", subject)
        e = html.escape
        issue = {
            "title": f"SZN Roundup - {date:%a %b} {date.day}", "subject": subject, "preheader": e(rec["desc"], False),
            "hero": e(rec["title"], False) + ".", "recipe_url": rec["url"], "recipe_img": rec["img"],
            "recipe_title": e(rec["title"]), "recipe_blurb": e(rec["blurb"], False), "products": rec["products"],
            "ig_heading": "This week on Instagram." if max(p["age"] for p in posts) <= 7 else "Latest on Instagram.",
            "intro": "Three recipes from our Instagram. Tap one to see how it's made.",
            "posts": [{"link": p["link"], "img": f"{base}/{p['file']}", "title": e(p["title"], False),
                       "cta": "Watch" if p["video"] else "See the recipe"} for p in posts]}
        with open(path, "w") as f:
            f.write(render(issue))
        tried += 1
        note = layout_problems(path)
        if not note or tried == 5:
            break
    else:
        if not tried:
            raise Stop("No suitable recipe found")
    if note:
        print("Layout note, sending anyway:", note)
    check(issue, path)
    issue.update(date=str(date), codes=[p["code"] for p in posts])
    save(CURRENT, issue)
    print("Built", issue["title"], "| subject:", issue["subject"])
    print("Recipe:", issue["recipe_url"])
    for p in posts:
        print("Post:", p["title"], p["link"])


def check(issue, path):
    text = open(path).read()
    if len(text) > 290000:
        raise Stop("Email is too long for Zoho")
    for tag in ("$[LI:UNSUBSCRIBE]$", "$[LI:UPDATEPROFILE]$"):
        if tag not in text:
            raise Stop("Unsubscribe or preferences link is missing")
    if re.search(r"bit\.ly|undefined|>None<|\{c\[", text):
        raise Stop("Leftover text in the email")
    if not 5 < len(issue["subject"]) <= 90:
        raise Stop("Subject line length looks wrong: " + issue["subject"])
    urls = set(html.unescape(u) for u in re.findall(r'(?:href|src)="(https://[^"]+)"', text))
    # Instagram refuses automated visits; Buffer confirms those posts are live.
    urls = sorted(u for u in urls if "instagram.com" not in u and not u.startswith(CFG["pages_url"]))
    with ThreadPoolExecutor(4) as pool:
        for u, r in zip(urls, pool.map(get, urls)):
            if r.status_code != 200:
                raise Stop("Broken link or image: " + u)


# ---------- Zoho ----------
def zoho_token():
    need = ("ZOHO_CLIENT_ID", "ZOHO_CLIENT_SECRET", "ZOHO_REFRESH_TOKEN")
    if any(not os.environ.get(k) for k in need):
        raise Stop("The Zoho keys are not set")
    r = requests.post("https://accounts.zoho.com/oauth/v2/token", timeout=30, data={
        "client_id": os.environ[need[0]], "client_secret": os.environ[need[1]],
        "refresh_token": os.environ[need[2]], "grant_type": "refresh_token"})
    tok = r.json().get("access_token")
    if not tok:
        raise Stop("Zoho did not accept the key: " + str(r.json().get("error")))
    return tok


def zoho(tok, path, **data):
    r = requests.post("https://marketingautomation.zoho.com/api/v1/" + path, timeout=60,
                      headers={"Authorization": "Zoho-oauthtoken " + tok}, data={"resfmt": "JSON", **data})
    try:
        return r.json()
    except ValueError:
        raise Stop(f"Zoho {path} gave an unreadable answer ({r.status_code})")


def topic_id(tok):
    if CFG.get("topic_id"):
        return CFG["topic_id"]
    r = requests.get("https://ma.zoho.com/api/v1/topics", timeout=60, headers={"Authorization": "Zoho-oauthtoken " + tok},
                     params={"details": "{from_index:0,range:100}"})
    try:
        data = r.json()
    except ValueError:
        raise Stop(f"Zoho topics gave an unreadable answer ({r.status_code})")
    if str(data.get("code")) == "4016":
        return ""  # topics are not switched on for this account
    hits = [str(t["topicId"]) for t in data.get("topicDetails", []) if t.get("topicName", "").strip().lower() == CFG["topic_name"].lower()]
    if len(hits) != 1:
        raise Stop(f"Could not find the topic '{CFG['topic_name']}' ({data.get('code')} {data.get('message')})")
    return hits[0]


def segment_id(tok):
    if CFG.get("segment_id"):
        return CFG["segment_id"]
    found = {}
    for lst in zoho(tok, "getmailinglists", range=100).get("list_of_details", []):
        seg = lst.get("segments") or "{}"
        seg = json.loads(seg) if isinstance(seg, str) else seg
        for k, v in (seg.items() if isinstance(seg, dict) else []):
            found[str(k)] = str(v)
    want = CFG["segment_name"].lower()  # exact match only, so it can never go to a wider audience
    hits = {k for k, v in found.items() if v.strip().lower() == want} | {v for k, v in found.items() if k.strip().lower() == want}
    hits = [x for x in hits if x.isdigit()]
    if len(hits) != 1:
        raise Stop(f"Could not find exactly one segment called '{CFG['segment_name']}'. Run discover.")
    return hits[0]


def discover():
    """Logs are public: print structure and segment names only, never contacts, owners or list keys."""
    tok = zoho_token()
    head = {"Authorization": "Zoho-oauthtoken " + tok}
    for host in ("marketingautomation.zoho.com", "ma.zoho.com"):
        for method in ("POST", "GET"):
            r = requests.request(method, f"https://{host}/api/v1/getmailinglists", headers=head, timeout=60,
                                 params={"resfmt": "JSON", "sort": "asc", "fromindex": 1, "range": 20})
            try:
                d = r.json()
            except ValueError:
                d = {}
            lists = d.get("list_of_details") or []
            print(host, method, r.status_code, r.headers.get("content-type"), "| code", d.get("code", d.get("Code")),
                  "|", d.get("message"), "| lists", len(lists))
            for x in lists:
                print("   fields", sorted(x), "| segments", str(x.get("segments"))[:600])
    for host in ("ma.zoho.com", "marketingautomation.zoho.com"):
        r = requests.get(f"https://{host}/api/v1/topics", headers=head, timeout=60, params={"details": "{from_index:0,range:20}"})
        body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))[:200]
        print("topics", host, r.status_code, r.headers.get("content-type"), "|", [t.get("topicName") for t in r.json().get("topicDetails", [])]
              if "topicDetails" in r.text else body)


def campaign(mode):
    issue, history = load(CURRENT), load(HISTORY)
    if issue["date"] != str(now().date()) and mode == "send":
        raise Stop("The built issue is not for today")
    url = f"{CFG['pages_url']}/issues/{issue['date']}.html"
    for _ in range(20):
        r = requests.get(url, headers=UA, timeout=30)
        if r.status_code == 200 and html.escape(issue["recipe_url"]) in r.text:
            break
        time.sleep(15)
    else:
        raise Stop("The public copy of the email did not appear at " + url)
    for p in issue["posts"]:
        if get(p["img"]).status_code != 200:
            raise Stop("Cover photo is not public yet: " + p["img"])
    tok = zoho_token()
    args = {"campaignname": issue["title"] + ("" if mode == "send" else " (automation test)"), "from_email": CFG["from_email"],
            "from_name": CFG["from_name"], "subject": issue["subject"], "content_url": url,
            "segments": f"[{segment_id(tok)}]"}
    topic = topic_id(tok)
    if topic:
        args["topicId"] = topic
    made = zoho(tok, "createCampaign", **args)
    key = made.get("campaignKey") or made.get("campaignkey")
    if str(made.get("code")) not in ("200", "0") or not key:
        raise Stop(f"Zoho did not create the campaign: {made.get('code')} {made.get('message')}")
    print("Campaign created in Zoho:", args["campaignname"])
    if mode != "send":
        print("Draft only. Nothing was sent.")
        return
    reserve()
    push(f"Sending {issue['title']}")  # if this fails we stop here, before anything is sent
    history = load(HISTORY)
    sent = zoho(tok, "sendcampaign", campaignkey=key)
    sent = sent.get("response", sent)
    entry = next(h for h in history["issues"] if h["date"] == issue["date"])
    entry["status"] = "submitted" if str(sent.get("code")) in ("200", "0") else "failed"
    save(HISTORY, history)
    push(f"{issue['title']}: {entry['status']}")
    print("Zoho answered:", sent.get("code"), sent.get("message"), sent.get("campaign_status"))
    if entry["status"] == "failed":
        raise Stop("Zoho did not accept the send. It will not be retried, so nobody gets it twice.")


def reserve():
    """Record the issue before sending, so a rerun can't send it again."""
    issue, history = load(CURRENT), load(HISTORY)
    if any(h["date"] == issue["date"] for h in history["issues"]):
        raise Stop("This issue was already sent or attempted")
    history["issues"].append({"date": issue["date"], "recipe": issue["recipe_url"], "posts": issue["codes"], "status": "sending"})
    save(HISTORY, history)


def push(message):
    for cmd in (["git", "add", "history.json", "site"], ["git", "commit", "-m", message], ["git", "push"]):
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if r.returncode and "nothing to commit" not in r.stdout:
            raise Stop("Could not save the record to GitHub: " + (r.stderr or r.stdout)[-200:])


def due():
    """Is a scheduled run meant to send right now?"""
    n, history = now(), load(HISTORY)
    ok = (n.weekday() in (1, 4) and str(n.date()) >= CFG["start_date"] and (9, 45) <= (n.hour, n.minute) < (15, 0)
          and not any(h["date"] == str(n.date()) for h in history["issues"]))
    print("yes" if ok else "no")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("cmd", choices=["build", "zoho", "discover", "due", "save"])
    a.add_argument("--mode", choices=["draft", "send"], default="draft")
    a.add_argument("--date")
    a = a.parse_args()
    try:
        if a.cmd == "build":
            build(dt.date.fromisoformat(a.date) if a.date else now().date())
        elif a.cmd == "zoho":
            campaign(a.mode)
        else:
            {"discover": discover, "due": due, "save": lambda: push("Build the next issue")}[a.cmd]()
    except Stop as err:
        print("STOPPED, nothing further was sent:", err)
        sys.exit(1)
