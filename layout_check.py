"""Text orphans and sideways overflow at email widths. Exit 3 when something is found."""
import os, re, sys
from playwright.sync_api import sync_playwright
JS='''()=>{const out=[];
const walk=e=>{ if(e.children.length && [...e.children].some(c=>!['B','A','BR','SPAN'].includes(c.tagName))) {[...e.children].forEach(walk);return;}
 if(e.classList.contains('pwname')) return; const t=e.innerText&&e.innerText.trim(); if(!t||t.split(/\\s+/).length<2) return;
 const r=document.createRange(); r.selectNodeContents(e);
 const rects=[...r.getClientRects()].filter(x=>x.width>0);
 const tops=[...new Set(rects.map(x=>Math.round(x.top)))].sort((a,b)=>a-b); if(tops.length<2) return;
 // words on last line
 const words=[]; const tw=document.createTreeWalker(e,NodeFilter.SHOW_TEXT); let n;
 while(n=tw.nextNode()){ const re=/\\S+/g; let m; while(m=re.exec(n.data)){ const rr=document.createRange(); rr.setStart(n,m.index); rr.setEnd(n,m.index+m[0].length); const b=rr.getClientRects()[0]; if(b) words.push({w:m[0],top:Math.round(b.top)});}}
 const lastTop=Math.max(...words.map(x=>x.top)); const lw=words.filter(x=>Math.abs(x.top-lastTop)<3);
 const joined=lw.map(x=>x.w).join(' ');
 if(lw.length<2 && !joined.includes('\\u00a0')) out.push('ORPHAN: "'+joined+'" in: '+t.slice(0,50));
};
walk(document.body); return out;}'''
found, broken = [], []
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (640, 390):
        pg = b.new_page(viewport={"width": w, "height": 900})
        pg.goto("file://" + os.path.abspath(sys.argv[1])); pg.wait_for_timeout(500)
        found += [f"{w}: {x}" for x in pg.evaluate(JS)]
        text = pg.evaluate("document.body.innerText").lower()
        for need in ("get the recipe", "made with", "on instagram.", "join us on instagram", "unsubscribe"):
            if need not in text: broken.append(f"{w}: '{need}' is not visible")
        for bad_text in re.findall(r"&#?\w+;", text): broken.append(f"{w}: garbled text {bad_text}")
        cards = pg.evaluate("[...document.querySelectorAll('.iglink')].filter(e=>e.offsetHeight>100).length")
        if cards != 3: broken.append(f"{w}: {cards} of 3 Instagram cards show")
        bad = pg.evaluate("[...document.images].filter(i=>i.offsetParent&&i.complete&&!i.naturalWidth).map(i=>i.src)")
        broken += [f"{w}: image failed {x}" for x in bad]
        wide = pg.evaluate("document.documentElement.scrollWidth")
        if wide > w: found.append(f"{w}: content is {wide}px wide")
        if len(sys.argv) > 2: pg.wait_for_timeout(2500); pg.screenshot(path=f"{sys.argv[2]}-{w}.png", full_page=True)
    b.close()
if broken:
    print("\n".join(broken)); sys.exit(4)
print("\n".join(found)); sys.exit(3 if found else 0)
