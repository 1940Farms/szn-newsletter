import html, re

CREAM = "#F5EFE4"; INK = "#171612"; CARD = "#24221D"; RED = "#B72E2C"; GREY = "#5A5650"; PINK = "#E8B4A8"
HEAD = "Impact,'HelveticaNeue-CondensedBlack','Helvetica Neue Condensed Black','Avenir Next Condensed','Roboto Condensed',sans-serif-condensed,'Arial Black',Arial,sans-serif"
BODY = "Helvetica,Arial,sans-serif"
SITE = "https://www.sznspiceco.com"
IG = "https://www.instagram.com/cookingwithszn/"
ORI = "https://orion.zohoecommerce.com/741414535/"
LOGO = "https://stratus.campaign-image.com/images/17976047891471_szn-logo-full-white-email_zc_v1_1_1469281000002644011.png"
HEADER_GIF = "https://stratus.campaign-image.com/images/szn_animated_logo___email_red_zc_v5_1469281000002644011.gif"
COWBOY = "https://stratus.campaign-image.com/images/szn_cowboy___email_red_zc_v5_1469281000002644011.png"
ICON = lambda name, col: f"https://img.icons8.com/ios-filled/100/{col}/{name}.png"

def nb(t, most=99):
    """Keep the last two words together, unless that makes a piece too wide for a phone."""
    parts = re.split(r'(<br>)', t); out = []
    for x in parts:
        if x == '<br>': out.append(x); continue
        m = re.match(r'^(.*\S)\s+(\S+)$', x, re.S)
        out.append(m.group(1) + '&nbsp;' + m.group(2) if m and '<' not in m.group(2) and len(x.split()) >= 3 and len(html.unescape(' '.join(x.split()[-2:]))) <= most else x)
    return ''.join(out)

def p(text, color, size=16, mb=0, extra=""):
    return f'<p style="margin:0 0 {mb}px 0; font-family:{BODY}; font-size:{size}px; line-height:{int(size*1.55)}px; color:{color};{extra}">{nb(text)}</p>'

def h(text, size, color, lh, mb=0, align="left"):
    return f'<h2 class="hd" style="margin:0 0 {mb}px 0; font-family:{HEAD}; font-size:{size}px; line-height:{lh}px; font-weight:900; text-transform:uppercase; letter-spacing:0.5px; color:{color}; text-align:{align};">{nb(text)}</h2>'

def sticker(label, href, bg, fg, shadow, icon=None, width=None, pad="15px 26px", size=14):
    """Bulletproof 'sticker' button: solid face + hard offset shadow (outer cell shows on right/bottom)."""
    ic = f'<img src="{icon}" width="18" height="18" alt="" style="display:inline-block;vertical-align:-4px;width:18px;height:18px;margin-right:10px;border:0;">' if icon else ""
    w = f'width="{width}"' if width else ""
    return f'''<table role="presentation" cellspacing="0" cellpadding="0" {w} style="display:inline-table;"><tr>
<td bgcolor="{shadow}" style="background:{shadow}; padding:0 5px 5px 0;">
<table role="presentation" cellspacing="0" cellpadding="0" width="100%"><tr>
<td align="center" bgcolor="{bg}" style="background:{bg}; border:2px solid {shadow};">
<a href="{href}" target="_blank" style="display:block; padding:{pad}; font-family:{HEAD}; font-size:{size+3}px; font-weight:900; letter-spacing:1px; text-transform:uppercase; color:{fg}; text-decoration:none; white-space:nowrap;">{ic}{label}</a>
</td></tr></table></td></tr></table>'''

def navtile(label, href, icon, pad):
    return f'''<td width="33%" valign="top" style="{pad}">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>
<td bgcolor="{INK}" style="background:{INK}; padding:0 5px 5px 0;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>
<td align="center" bgcolor="{CREAM}" style="background:{CREAM}; border:2px solid {INK};">
<a href="{href}" target="_blank" style="display:block; padding:12px 4px 11px 4px; text-decoration:none;">
<img src="{icon}" width="22" height="22" alt="{label}" style="display:block; margin:0 auto 6px auto; width:22px; height:22px; border:0;">
<span class="hd" style="font-family:{HEAD}; font-size:19px; line-height:19px; font-weight:700; letter-spacing:0.5px; text-transform:uppercase; color:{INK}; white-space:nowrap;">{label}</span>
</a></td></tr></table></td></tr></table></td>'''

def ig_card(post, last):
    pad = "" if last else "padding-right:12px;"
    img = html.escape(post['img'])
    return f'''<td class="col" width="33%" valign="top" style="{pad}">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="width:100%; border:2px solid {INK};">
<tr><td class="igcard" height="230" valign="top" background="{img}" bgcolor="{CARD}" style="height:230px; background-color:{CARD}; background-image:url('{img}'); background-size:cover; background-position:center center; background-repeat:no-repeat;">
<a href="{post['link']}" target="_blank" class="iglink" style="display:block; height:230px; font-size:0; line-height:0; text-decoration:none;" aria-label="{post['title']}">&nbsp;</a>
</td></tr>
<tr><td align="center" valign="middle" height="66" bgcolor="{INK}" style="height:66px; background-color:{INK}; padding:8px 8px 10px 8px; text-align:center;">
<a href="{post['link']}" target="_blank" style="display:block; text-decoration:none; text-align:center;">
<span class="hd" style="display:block; margin:0 0 6px 0; font-family:{HEAD}; font-size:16px; line-height:18px; font-weight:900; text-transform:uppercase; color:#FFFFFF; text-align:center;">{nb(post['title'])}</span>
<span style="display:block; font-family:{BODY}; font-size:11px; font-weight:700; letter-spacing:1px; text-transform:uppercase; color:{PINK}; text-align:center;">{post['cta'].replace(' ','&nbsp;')}&nbsp;&rarr;</span>
</a>
</td></tr></table></td>'''

def product_wide(prod):
    """One product: big bottle, what it tastes like, and a real button."""
    return f'''<td valign="top">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:{CARD}; border:1px solid #3A3731;"><tr>
<td class="pwimg" width="150" align="center" valign="middle" style="width:150px; padding:20px 0;"><a href="{prod['url']}" target="_blank"><img src="{prod.get('big') or prod['img']}" height="190" alt="{prod['name']}" style="display:block;height:190px;width:auto;margin:0 auto;color:{CREAM};font-family:{BODY};font-size:11px;"></a></td>
<td valign="middle" style="padding:20px 24px 20px 4px;">
<p class="hd pwname" style="margin:0 0 10px 0; font-family:{HEAD}; font-size:34px; line-height:34px; font-weight:900; text-transform:uppercase; letter-spacing:0.5px; color:#FFFFFF;">{nb(prod['name'], 13)}</p>
{p(prod['about'], CREAM, 15, 16)}
{sticker("Shop it", prod['url'], CREAM, INK, RED, pad="10px 20px", size=12)}
</td></tr></table></td>'''

def product(prod, last, n=2):
    if n == 1 and prod.get("about"):
        return product_wide(prod)
    pad = "" if last else "padding-right:12px;"
    w = f"{100//n}%"
    extra = f'''<br><a href="{prod['extra_url']}" target="_blank" style="display:inline-block; margin-top:10px; font-family:{BODY}; font-size:11px; font-weight:700; letter-spacing:1px; text-transform:uppercase; color:{PINK}; text-decoration:none;">{nb(prod['extra'])}&nbsp;&rarr;</a>''' if prod.get('extra') else ""
    return f'''<td class="col" width="{w}" valign="top" style="{pad}">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:{CARD}; border:1px solid #3A3731;"><tr>
<td width="110" align="center" valign="middle" style="padding:6px 0 6px 6px;"><a href="{prod['url']}" target="_blank"><img src="{prod['img']}" width="110" alt="{prod['name']}" style="display:block;width:110px;height:auto;color:{CREAM};font-family:{BODY};font-size:11px;"></a></td>
<td valign="middle" style="padding:12px 12px 12px 4px;">
<p class="hd" style="margin:0 0 8px 0; font-family:{HEAD}; font-size:21px; line-height:21px; font-weight:900; text-transform:uppercase; color:#FFFFFF;">{prod['name']}</p>
<a href="{prod['url']}" target="_blank" style="font-family:{BODY}; font-size:11px; font-weight:700; letter-spacing:1px; text-transform:uppercase; color:{PINK}; text-decoration:none;">Shop&nbsp;&rarr;</a>{extra}
</td></tr></table></td>'''

def build(c):
    ig = "".join(ig_card(x, i == len(c['posts'])-1) for i, x in enumerate(c['posts']))
    prods = "".join(product(x, i == len(c['products'])-1, len(c['products'])) for i, x in enumerate(c['products']))
    return f'''<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="x-apple-disable-message-reformatting">
<title>{c['title']}</title>
<style>
 body{{margin:0;padding:0;background:{CREAM};}} img{{border:0;}} table{{border-collapse:collapse;}}
 @media only screen and (max-width:620px){{
  .wrap{{width:100%!important;}} .px{{padding-left:20px!important;padding-right:20px!important;}}
  .col{{display:block!important;width:100%!important;padding:0 0 14px 0!important;}}
  .hero{{font-size:50px!important;line-height:46px!important;}} .igcard{{height:300px!important;}} .iglink{{height:300px!important;}}
  .mast{{height:250px!important;}} .sharebig{{font-size:64px!important;line-height:56px!important;}}
  .pwimg{{width:112px!important;}} .pwname{{font-size:26px!important;line-height:26px!important;}}
  .bottles{{display:none!important;}} .mlogo{{display:block!important;width:100%!important;padding:0 0 16px 0!important;}} .mlogo img{{margin:0 auto!important;width:170px!important;}} .mnav{{display:block!important;width:100%!important;}} .mob{{display:block!important;max-height:none!important;overflow:visible!important;}} .desk{{display:none!important;}} .fimg{{display:block!important;width:auto!important;height:220px!important;}} .fimglink{{height:220px!important;}} .fgap{{display:none!important;}} .ftext{{display:block!important;width:100%!important;padding-top:22px!important;}} .sharecol{{width:100%!important;}}
 }}
</style></head>
<body style="margin:0;padding:0;background:{CREAM};">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;">{c['preheader']}{"&#8199;&#65279;&#847; " * 60}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:{CREAM};"><tr><td align="center" style="padding:0;">
<table role="presentation" class="wrap" width="600" cellspacing="0" cellpadding="0" style="width:600px;max-width:600px;">

<!-- Masthead: rodeo poster, animated logo + nav -->
<tr><td bgcolor="{RED}" style="background:{RED}; padding:12px;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="border:5px double {CREAM};"><tr><td style="padding:18px 20px;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>
<td class="mlogo" width="176" align="left" valign="middle" style="width:176px; padding-right:18px;">
<a href="{SITE}" target="_blank"><img src="{HEADER_GIF}" width="176" alt="SZN Spice Co." style="display:block;width:176px;height:auto;color:{CREAM};font-family:{HEAD};font-size:32px;font-weight:900;"></a>
</td>
<td class="mnav" valign="middle">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="table-layout:fixed;"><tr>
{navtile("Shop", SITE + "/categories/shop", ICON("shopping-bag", "171612"), "padding-right:8px;")}
{navtile("Recipes", SITE + "/blogs", ICON("cookbook", "171612"), "padding:0 4px;")}
{navtile("Find SZN", SITE + "/page/find-szn", ICON("marker", "171612"), "padding-left:8px;")}
</tr></table>
</td></tr></table>
</td></tr></table>
</td></tr>

<!-- Feature recipe -->
<tr><td class="px" style="background:{INK}; padding:36px 32px 40px 32px;">
<!--[if !mso]><!--><div class="mob" style="display:none;max-height:0;overflow:hidden;mso-hide:all;">
<h1 class="hd" style="margin:0 0 18px 0; font-family:{HEAD}; font-size:50px; line-height:46px; font-weight:900; text-transform:uppercase; letter-spacing:0.5px; color:#FFFFFF;">{nb(c['hero'], 13)}</h1>
</div><!--<![endif]-->
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>
<td class="fimg" width="240" height="300" valign="top" background="{c['recipe_img']}" bgcolor="{CARD}" style="width:240px; height:300px; background-color:{CARD}; background-image:url('{c['recipe_img']}'); background-size:cover; background-position:center center; background-repeat:no-repeat; border:2px solid {CREAM};">
<a href="{c['recipe_url']}" target="_blank" class="fimglink" style="display:block; height:300px; font-size:0; line-height:0; text-decoration:none;" aria-label="{c['recipe_title']}">&nbsp;</a>
</td>
<td class="fgap" width="26" style="width:26px; font-size:0; line-height:0;">&nbsp;</td>
<td class="ftext" valign="middle">
<h1 class="hd desk" style="margin:0 0 14px 0; font-family:{HEAD}; font-size:44px; line-height:42px; font-weight:900; text-transform:uppercase; letter-spacing:0.5px; color:#FFFFFF;">{nb(c['hero'], 13)}</h1>
{p(c['recipe_blurb'], CREAM, 16, 24)}
{sticker("Get the recipe", c['recipe_url'], RED, "#FFFFFF", CREAM)}
</td></tr></table>
<div style="height:30px;line-height:30px;">&nbsp;</div>
{p("Made with", "#BDB5A6", 14, 10)}
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="table-layout:fixed;"><tr>{prods}</tr></table>
</td></tr>

<!-- Instagram -->
<tr><td class="px" style="background:{CREAM}; padding:46px 32px 44px 32px;">
{h(c.get("ig_heading","This week on Instagram."), 44, INK, 42, 12)}
{p(c['intro'], INK, 16, 24)}
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="table-layout:fixed;"><tr>{ig}</tr></table>
</td></tr>

<!-- Share band -->
<tr><td class="px" style="background:{RED}; padding:44px 32px 46px 32px;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>
<td class="sharecol" valign="middle" width="54%">
<p class="hd sharebig" style="margin:0 0 16px 0; font-family:{HEAD}; font-size:72px; line-height:62px; font-weight:900; text-transform:uppercase; letter-spacing:0.5px; color:{CREAM};">Shake&nbsp;it.<br>Make&nbsp;it.<br>Share&nbsp;it.</p>
{p("Made something worth sharing? Tag <b>@cookingwithszn</b> so we can see your&nbsp;take.", "#FFFFFF", 16, 24)}
{sticker("Join us on Instagram", IG, CREAM, INK, INK, icon=ICON("instagram-new", "171612"))}
</td>
<td class="bottles" valign="middle" align="center" width="46%" style="padding-right:20px;">
<img src="{COWBOY}" width="140" alt="" style="display:block;margin:0 auto;width:140px;height:auto;">
</td></tr></table>
</td></tr>

<!-- Footer -->
<tr><td class="px" align="center" style="background:{CREAM}; padding:34px 32px 40px 32px;">
<p style="margin:0 0 18px 0; font-family:{BODY}; font-size:12px; font-weight:700; letter-spacing:1px; text-transform:uppercase;">
<a href="{SITE}/categories/shop" style="color:{INK};text-decoration:none;">Shop</a>&nbsp;&nbsp;&middot;&nbsp;&nbsp;<a href="{SITE}/blogs" style="color:{INK};text-decoration:none;">Recipes</a>&nbsp;&nbsp;&middot;&nbsp;&nbsp;<a href="{SITE}/page/our-story" style="color:{INK};text-decoration:none;">Our Story</a>&nbsp;&nbsp;&middot;&nbsp;&nbsp;<a href="{SITE}/page/find-szn" style="color:{INK};text-decoration:none;">Find SZN</a></p>
{p("You're getting this because you joined the SZN list at sznspiceco.com.", GREY, 13, 8)}
{p("SZN Spice Co. / 1940 Farms Inc. &middot; 145 Wharncliffe Rd S, Suite 101, London,&nbsp;ON&nbsp;N6J&nbsp;2K4", GREY, 13, 8)}
<p style="margin:0; font-family:{BODY}; font-size:13px; line-height:20px;"><a href="{SITE}/page/privacy-policy" style="color:{GREY};">Privacy Policy</a>&nbsp;&nbsp;&middot;&nbsp;&nbsp;<a href="$[LI:UPDATEPROFILE]$" style="color:{GREY};">Manage preferences</a>&nbsp;&nbsp;&middot;&nbsp;&nbsp;<a href="$[LI:UNSUBSCRIBE]$" style="color:{GREY};">Unsubscribe</a></p>
</td></tr>

</table></td></tr></table>
</body></html>'''


def main():
    import json, sys, os
    if len(sys.argv) < 3:
        print("usage: build_roundup.py issue.json out_dir"); sys.exit(1)
    c = json.load(open(sys.argv[1]))
    for pr in c.get("products", []):
        pr.setdefault("extra", None)
    out = build(c)
    TOK = r"(?:&rarr;|[A-Za-z0-9.,'\u2019@!?\-]+)"
    def glue(m):
        return '<span style="white-space:nowrap;">' + m.group(0).replace('&nbsp;', ' ') + '</span>'
    body_start = out.index('<body')
    out = out[:body_start] + re.sub(TOK + r"(?:&nbsp;" + TOK + r")+", glue, out[body_start:])
    os.makedirs(sys.argv[2], exist_ok=True)
    full = os.path.join(sys.argv[2], c["title"] + ".html")
    open(full, "w").write(out)
    mini = re.sub(r'<!--.*?-->', '', out, flags=re.S); mini = re.sub(r'\n\s*', '\n', mini)
    open(os.path.join(sys.argv[2], "min.html"), "w").write(mini)
    print("ok", full, len(mini))

if __name__ == "__main__":
    main()
