"""Dark, mobile-first redesign layered over the existing page (Dec 2026).

Loaded last so it overrides the older styles without touching the page's structure or scripts.
Look: deep slate background, one muted gold accent (soft enough for HDR screens), condensed
uppercase headings, monospace numbers with gold/silver/copper unit letters, and items shown with
their in-game icon and rarity color.
"""
import json, os

META_PATH = '/home/claude/legacycrafting/data/item_meta.json'
META = json.load(open(META_PATH)) if os.path.exists(META_PATH) else {}
QCODE = {'POOR': 'p', 'COMMON': 'c', 'UNCOMMON': 'u', 'RARE': 'r', 'EPIC': 'e', 'LEGENDARY': 'l'}

def icon_map():
    """name -> [item id, rarity letter], for the page's scripts."""
    return {n: [m['id'], QCODE.get(m.get('q'), 'c')] for n, m in META.items()}

def qclass(name):
    m = META.get(name)
    return 'q-' + QCODE.get(m.get('q'), 'c') if m else 'q-c'

def item_icon(name, size='', prof=None):
    m = META.get(name)
    cls = f'ii {qclass(name)}{" " + size if size else ""}'
    if m and os.path.exists(f'/home/claude/legacycrafting/icons/items/{m["id"]}.jpg'):
        return f'<img class="{cls}" src="icons/items/{m["id"]}.jpg" alt="" loading="lazy" width="28" height="28">'
    if prof and os.path.exists(f'/home/claude/legacycrafting/icons/prof/{prof}.jpg'):
        # A recipe that makes no item (an enchant, say): the profession's icon
        return f'<img class="ii q-c" src="icons/prof/{prof}.jpg" alt="" loading="lazy" width="28" height="28">'
    return f'<span class="{cls} noimg" aria-hidden="true"></span>'

FONTS = ('https://fonts.googleapis.com/css2?family=Rajdhani:wght@600;700&family=JetBrains+Mono:wght@400;500'
         '&family=Inter:wght@400;500;600&display=swap')

TOPBAR = '''<div class="topbar" role="banner"><div class="tb-in">
  <a class="brand" href="#costs" aria-label="Legacy Crafting, home"><span class="mark" aria-hidden="true"><span>LC</span></span><span class="wm1">Legacy</span><span class="wm2">Crafting</span></a>
  <nav class="secnav" aria-label="Sections"><a href="#costs" data-sec="leveling">Profession leveling</a><a href="#market" data-sec="market">Market</a><a href="#crafting" data-sec="crafting">Crafting</a></nav>
  <button class="mktbtn locbtn" type="button" data-sheet="loc" aria-haspopup="dialog" aria-controls="mktsheet" aria-expanded="false" title="Region, faction and city"><span class="dot" aria-hidden="true"></span><span class="mktlbl">US</span><svg viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5 6 6.5 11 1.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></button>
  <button class="mktbtn rulebtn" type="button" data-sheet="rule" aria-haspopup="dialog" aria-controls="mktsheet" aria-expanded="false" title="Ruleset"><span class="mktlbl">Normal</span><svg viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5 6 6.5 11 1.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></button>
  <a class="tbaddon" href="#addon">Addon</a>
</div></div>'''

SHEET_OPEN = '''<div class="sheet" id="mktsheet" hidden><div class="sheet-bd" data-close></div>
<div class="sheet-pn" role="dialog" aria-modal="true" aria-labelledby="sheet-t"><div class="grab" aria-hidden="true"></div>
<h2 id="sheet-t">Your location</h2>'''
SHEET_CLOSE = '''<button class="sheet-done" type="button" data-close>Show these prices</button></div></div>'''

CSS = r'''<style id="theme">
:root,:root[data-theme]{color-scheme:dark;
  --bg:#09090b;--s1:#111114;--s2:#17171c;--s3:#1f1f26;--line:#24242c;--line2:#33333e;
  --ink:#e9e7f0;--ink2:#c5c2d0;--muted:#8e8b9b;--gold:#a66bff;--gold2:#c39bff;--green:#7cc47a;--red:#e2858b;--blue:#6fa6e8;
  --glow:0 0 18px rgba(166,107,255,.28);--on:#0d0817;--maxw:1480px;
  --card:var(--s1);--band:#15151a;--band2:#0f0f12;--code:#060608;
  --fd:"Rajdhani","Arial Narrow",system-ui,sans-serif;--fm:"JetBrains Mono",ui-monospace,Menlo,monospace;
  --qp:#9d9d9d;--qc:#e6e6e6;--qu:#72c95a;--qr:#5fa2ea;--qe:#b07ee8;--ql:#e7984c}
html body{background:var(--bg);color:var(--ink);font:15px/1.55 Inter,system-ui,-apple-system,"Segoe UI",sans-serif}
html{scroll-padding-top:112px}
body h1,body h2,body h3{font-family:var(--fd);font-weight:700;text-transform:uppercase;letter-spacing:.01em;line-height:1.02;color:var(--ink)}
body h2{font-size:clamp(30px,6vw,44px)}body h3{font-size:22px;margin:30px 0 10px}
body a{color:var(--gold2)}body .muted{color:var(--muted)}
body p{color:var(--ink2)}
body .band{padding:clamp(22px,4vw,48px) max(4.5vw,16px)}body .wrap{max-width:var(--maxw)}

/* money: mono digits, colored unit letters */
.mu{font-size:.78em;margin:0 0 0 .04em;font-family:var(--fm)}.mv{white-space:nowrap}.mv-g,.mu-g{color:#d7b45a}.mv-s,.mu-s{color:#c3cad0}.mv-c,.mu-c{color:#c98757}
td.n,[data-bt],[data-all],[data-total],[data-net],.dp,.qty,.sl-v b,.sl-v span.v,.tile b,#f-cheap,#f-all{font-family:var(--fm);font-variant-numeric:tabular-nums;font-weight:500}

/* rarity */
.q-p{--q:var(--qp)}.q-c{--q:var(--qc)}.q-u{--q:var(--qu)}.q-r{--q:var(--qr)}.q-e{--q:var(--qe)}.q-l{--q:var(--ql)}
.ii{width:28px;height:28px;flex:none;border:1px solid var(--q,var(--line2));border-radius:3px;background:var(--s3);display:inline-block;vertical-align:middle;object-fit:cover}
.ii.lg{width:40px;height:40px}
.ii.noimg{background:linear-gradient(135deg,var(--s3),var(--s2))}
.nm{color:var(--q,var(--ink))}
a.live.nm,.it a{color:var(--q,var(--ink));text-decoration:none}
a.live:hover{text-decoration:underline}

/* top bar + market sheet */
.topbar{position:sticky;top:0;z-index:30;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.topbar{padding:0 max(4.5vw,16px)}
.tb-in{max-width:var(--maxw);margin:0 auto;display:flex;align-items:center;gap:10px;padding:8px 0}
.brand{display:flex;align-items:center;gap:8px;text-decoration:none;font-family:var(--fd);font-weight:700;font-size:clamp(18px,5vw,23px);white-space:nowrap;text-transform:uppercase;letter-spacing:.02em}
.brand .mark{display:grid;place-items:center;width:26px;height:26px;margin:0 4px;transform:rotate(45deg);border:2px solid var(--gold);border-radius:4px;box-shadow:var(--glow)}
.brand .mark span{transform:rotate(-45deg);color:var(--gold2);font-size:12px;line-height:1}
.brand .wm1{color:var(--ink)}.brand .wm2{color:var(--gold2)}
@media(max-width:560px){.brand .wm1,.brand .wm2{display:none}.mktbtn,.tbaddon{padding:0 10px;font-size:14px}.tb-in{gap:8px}}
.mktbtn{display:flex;align-items:center;gap:8px;white-space:nowrap;min-height:40px;padding:0 12px;border:1px solid var(--line2);border-radius:6px;background:var(--s1);color:var(--ink);font:700 15px var(--fd);letter-spacing:.06em;text-transform:uppercase;cursor:pointer}
.mktbtn:hover,.mktbtn[aria-expanded=true]{border-color:var(--gold);box-shadow:var(--glow)}
.locbtn{margin-left:auto}
.secnav{display:flex;align-items:stretch;gap:2px;margin-left:18px;align-self:stretch}
.secnav a{display:flex;align-items:center;padding:0 12px;font:600 15px var(--fd);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);text-decoration:none;border-bottom:3px solid transparent;margin-bottom:-9px;white-space:nowrap}
.secnav a:hover{color:var(--ink)}
.secnav a[aria-current=page]{color:var(--gold2);border-bottom-color:var(--gold);text-shadow:0 0 12px rgba(166,107,255,.45)}
.secnav a:focus-visible{outline:2px solid var(--gold2);outline-offset:-2px}
@media(max-width:899px){
  .tb-in{flex-wrap:wrap;row-gap:0}
  .secnav{order:10;flex-basis:100%;margin:6px 0 0;border-top:1px solid var(--line)}
  .secnav a{flex:1 1 auto;justify-content:center;min-height:42px;margin-bottom:-8px;padding:0 4px;font-size:13.5px;letter-spacing:.03em}
}
.mktbtn svg{width:11px;height:8px;color:var(--muted)}
.mktbtn .dot{width:9px;height:9px;border-radius:50%;background:var(--blue)}
.mktbtn.horde .dot{background:var(--red)}
.tbaddon{min-height:40px;display:flex;align-items:center;padding:0 12px;border:1px solid var(--gold);border-radius:6px;color:var(--gold2);font:600 14px var(--fd);letter-spacing:.06em;text-transform:uppercase;text-decoration:none;white-space:nowrap}
.mktbtn:focus-visible,.tbaddon:focus-visible,.sheet-done:focus-visible{outline:2px solid var(--gold2);outline-offset:2px}
.sheet[hidden]{display:none}
.sheet{position:fixed;inset:0;z-index:50;display:flex;align-items:flex-end;justify-content:center}
.sheet-bd{position:absolute;inset:0;background:rgba(4,6,6,.62);backdrop-filter:blur(3px)}
.sheet-pn{position:relative;width:min(640px,100%);max-height:88vh;overflow:auto;background:var(--s1);border:1px solid var(--line2);border-bottom:0;border-radius:16px 16px 0 0;padding:10px 20px 20px;box-shadow:0 -12px 40px rgba(0,0,0,.45)}
@media(min-width:700px){.sheet{align-items:center}.sheet-pn{border-radius:14px;border-bottom:1px solid var(--line2)}}
.grab{width:44px;height:4px;border-radius:2px;background:var(--line2);margin:0 auto 14px}
.sheet h2{font-size:24px;margin:0 0 6px}
.sheet .pick{background:none;border:0}
.sheet .pick .wrap{display:block;padding:0!important;max-width:none!important}
.sheet .pick .q{font:600 13px var(--fd);letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin:16px 0 8px}
.sheet .opts{display:grid;grid-template-columns:repeat(auto-fit,minmax(0,1fr));gap:0;border:1px solid var(--line2);border-radius:6px;overflow:hidden}
.sheet .mktopts{display:grid;grid-template-columns:1fr;gap:10px;border:0;overflow:visible}
.sheet .optgrp{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;border:1px solid var(--line2);border-radius:6px;overflow:hidden;gap:0}
.sheet .opt{border-radius:0;border:0;border-right:1px solid var(--line2);background:var(--bg);min-height:46px;padding:0 6px;font:600 15px var(--fd);letter-spacing:.04em;text-transform:uppercase;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sheet #cities{grid-template-columns:repeat(2,minmax(0,1fr))}.sheet #cities .opt{border-bottom:1px solid var(--line2)}.sheet #cities .opt:nth-child(2n){border-right:0}
.sheet .opt:last-child{border-right:0}
.sheet .opt[aria-pressed=true],.sheet .opt.alliance[aria-pressed=true],.sheet .opt.horde[aria-pressed=true]{background:var(--gold);color:var(--on)}
.sheet .pnote{margin-top:14px}
.sheet.m-loc [aria-label=Ruleset]{display:none}
.sheet.m-rule #q-fac,.sheet.m-rule [aria-labelledby=q-fac],.sheet.m-rule [aria-label=Region],.sheet.m-rule #q-city,.sheet.m-rule #cities{display:none}
.sheet-done{box-shadow:var(--glow);display:block;width:100%;margin-top:18px;min-height:52px;border:0;border-radius:6px;background:var(--gold);color:var(--on);font:700 17px var(--fd);letter-spacing:.08em;text-transform:uppercase;cursor:pointer}

/* hero */
body .hero.photo{background:
  radial-gradient(60% 70% at 85% 10%,rgba(166,107,255,.22),transparent 70%),
  radial-gradient(45% 55% at 0% 100%,rgba(166,107,255,.10),transparent 70%),
  linear-gradient(rgba(255,255,255,.025) 1px,transparent 1px) 0 0/32px 32px,
  linear-gradient(90deg,rgba(255,255,255,.025) 1px,transparent 1px) 0 0/32px 32px,
  var(--bg)!important;padding-block:40px 34px!important;min-height:0!important;border-bottom:1px solid var(--line)}
body .hero.photo::before{background:linear-gradient(180deg,transparent 60%,var(--bg))!important}
body .herocredit{display:none}
body .hero h1{font-size:clamp(40px,9vw,72px);text-transform:uppercase;margin:6px 0 12px}
body .hero .tag{font:600 13px var(--fd);letter-spacing:.14em;text-transform:uppercase;color:var(--gold)}
body .hero p{font-size:16px;color:var(--ink2);max-width:60ch}
body .hero .facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;margin:22px 0;border:1px solid var(--line2);background:var(--s1)}
body .hero .facts>span{display:flex;flex-direction:column;justify-content:flex-start;gap:6px;padding:14px 16px;border-right:1px solid var(--line2);font:600 12px var(--fd);letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
body .hero .facts>span:last-child{border-right:0}
body .hero.photo .wrap>div{max-width:680px}
body .hero .facts b{white-space:nowrap;font:500 clamp(22px,5vw,28px) var(--fm);letter-spacing:0;text-transform:none;color:var(--ink)}
body .hero .facts small{font:500 15px var(--fb,inherit);font-family:inherit;letter-spacing:0;text-transform:none;color:var(--ink2)}
body .hero .facts em{font-style:normal;font-size:13.5px;letter-spacing:0;text-transform:none;color:var(--muted);font-weight:400}
body .hero .facts .f-prof{display:flex;align-items:center;gap:10px;font:600 20px var(--fd);letter-spacing:.02em;text-transform:none;color:var(--ink)}
body .hero .facts .f-prof .pimg{width:36px;height:36px;border-color:var(--gold);box-shadow:var(--glow)}
body .hero .facts .f-icons{display:flex;gap:6px;flex-wrap:wrap}
body .hero .facts .f-icons .pimg{width:26px;height:26px}
body .hero .facts b .mu-g,body .hero .facts b .mu-s,body .hero .facts b .mu-c{font-size:.62em;margin-left:2px}
body .hero .facts .f-pts b{color:var(--gold2)}
@media(max-width:560px){body .hero .facts .f-prof{font-size:16px;gap:8px}body .hero .facts .f-prof .pimg{width:30px;height:30px}body .hero .facts small{font-size:14px}body .hero .facts{grid-template-columns:1fr 1fr}body .hero .facts>span:nth-child(2){border-right:0}body .hero .facts>span:nth-child(3){grid-column:1/-1;border-top:1px solid var(--line2)}}
body .herocta{display:inline-flex;align-items:center;min-height:48px;padding:0 20px;border:1px solid var(--gold);border-radius:6px;background:transparent;color:var(--gold2);font:700 16px var(--fd);letter-spacing:.08em;text-transform:uppercase;text-decoration:none}
body .herocredit{color:var(--muted)}
body .pick:not(.sheet .pick){display:none}

/* profession tabs */
body .tabs{position:sticky;top:var(--tbh,57px);z-index:20;background:var(--bg);border-bottom:1px solid var(--line)}
body .tabs{padding:0 max(4.5vw,16px)}
body .tabs .scroll{max-width:var(--maxw);padding:0;gap:2px}
body .tabs a{font:600 15px var(--fd);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);min-height:48px;padding:0 12px;border-bottom:3px solid transparent}
body .tabs a[aria-selected=true]{color:var(--gold2);border-bottom-color:var(--gold);text-shadow:0 0 12px rgba(166,107,255,.45)}
body .tabs a .gi,body .tabs a svg{color:currentColor}

body .panel,body .phead,body .tabs{--acc:var(--gold)!important}
body .tabs a[aria-selected=true]{border-bottom-color:var(--gold)!important}
/* generic tables -> quiet, dark */
body table{margin:10px 0}
body th{font:600 12px var(--fd);letter-spacing:.12em;text-transform:uppercase;color:var(--muted);border-bottom:1px solid var(--line2)}
body td{border-bottom:1px solid var(--line);color:var(--ink)}
body .badge{font:600 11px var(--fd)!important;letter-spacing:.1em;text-transform:uppercase;border-radius:3px!important;padding:2px 8px!important;background:color-mix(in srgb,var(--green) 22%,transparent);color:var(--green);border:1px solid color-mix(in srgb,var(--green) 45%,transparent)}
body .box{background:var(--s1);border:1px solid var(--line);border-radius:8px}
body .tip{border-left-color:var(--gold)}

/* overview: one card per profession */
body table.ovw thead{display:none}
body table.ovw,body table.ovw tbody{display:grid;gap:12px}
@media(min-width:760px){body table.ovw tbody{grid-template-columns:repeat(2,minmax(0,1fr))}}
body table.ovw tr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px 14px;padding:16px 18px 18px;background:var(--s1);border:1px solid var(--line);border-left:4px solid var(--gold);border-radius:4px}
body table.ovw td{border:0;padding:0;text-align:left;display:block;font-size:15px}
body table.ovw td::before{content:attr(data-l);display:block;float:none;width:auto;margin:0 0 2px;font:600 11.5px var(--fd);letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
body table.ovw td:first-child{grid-column:1/-1}
body table.ovw td:first-child::before{content:none}
body table.ovw .plink{font:700 28px var(--fd);text-transform:uppercase;letter-spacing:.01em;color:var(--ink);text-decoration:none;display:flex;align-items:center;gap:10px}
body table.ovw .plink svg{width:26px;height:26px;color:var(--gold)}
body table.ovw .badge{display:table;margin:6px 0 0}
body .nextpt{background:var(--s1);border:1px solid var(--line);border-left:4px solid var(--green);padding:12px 16px;border-radius:4px}
body .mktline{color:var(--ink2)}

/* deals */
body .nextpt{display:none!important}
/* addon download buttons */
body .dlrow{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px}
body .dl2{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 14px;border:1px solid var(--line2);border-radius:6px;color:var(--ink2);font:600 14px var(--fd);letter-spacing:.06em;text-transform:uppercase;text-decoration:none}
body .dl2:hover{border-color:var(--gold);color:var(--gold2)}
body .dl2 span{font-family:var(--fm);font-size:11.5px;color:var(--muted);text-transform:none;letter-spacing:0}
body .crmode{display:inline-flex;margin:14px 0 4px;border:1px solid var(--line2);border-radius:6px;overflow:hidden}
body .crmode button{background:none;border:0;color:var(--muted);font:600 14px var(--fd);letter-spacing:.06em;text-transform:uppercase;padding:9px 14px;cursor:pointer;min-height:40px}
body .crmode button+button{border-left:1px solid var(--line2)}
body .crmode button[aria-pressed=true]{background:color-mix(in srgb,var(--gold) 22%,transparent);color:var(--ink)}
body .crmode button:focus-visible{outline:2px solid var(--gold2);outline-offset:-2px}
body .crcdt{display:flex;width:fit-content;align-items:center;gap:9px;min-height:40px;font-size:14px;color:var(--ink2);cursor:pointer}
body .crcdt input{width:17px;height:17px;margin:0;accent-color:var(--gold);cursor:pointer}
body .crmodenote{font-size:13.5px;max-width:80ch;margin:6px 0 0}
body .crrow .crv{display:inline-block;margin-left:8px;vertical-align:2px;font-size:10px;padding:1px 6px}
body .crrow .crs small{display:block;font-family:inherit;font-size:11px;color:var(--muted)}
body .mkrow small.best{white-space:normal;overflow:visible}
body .mkrow small.best.up{color:#d7b45a}
body .mkrow small.best.dn{color:var(--muted)}
/* item tooltips, styled after the game's */
.itip{position:fixed;z-index:60;max-width:320px;min-width:200px;padding:9px 11px;background:rgba(6,6,14,.96);border:1px solid #5a5a6e;border-radius:4px;box-shadow:0 6px 24px rgba(0,0,0,.6);font:13px/1.4 Inter,system-ui,sans-serif;color:#fff;pointer-events:none}
.itip b{display:block;font-size:14px;font-weight:600;margin-bottom:2px}
.itip b.q-p{color:var(--qp)}.itip b.q-c{color:#fff}.itip b.q-u{color:var(--qu)}.itip b.q-r{color:var(--qr)}.itip b.q-e{color:var(--qe)}.itip b.q-l{color:var(--ql)}
.itip .two{display:flex;justify-content:space-between;gap:16px}
.itip .g{color:#1eff00}.itip .y{color:#ffd100}.itip .d{color:#9d9d9d}
.itip .sp{color:#fff;margin-top:2px}
.itip .mk{margin-top:8px;padding-top:7px;border-top:1px solid #3a3a48}
.itip .rg{margin-top:6px;color:#fff}
@media(prefers-reduced-motion:no-preference){.itip{transition:opacity .08s}}
body .flips{margin:6px 0 22px}
body .pathead,body .patrow{display:grid;grid-template-columns:28px minmax(0,1fr) 120px 132px 200px;gap:12px;align-items:center}
body .pathead{padding:6px 0;border-bottom:1px solid var(--line);font-size:12px;color:var(--muted)}
body .pathead span:first-child{grid-column:1/3}
body .pathead span:nth-child(n+2){text-align:right}
body .pathead span:nth-child(3){text-align:left}
body .patrow{padding:9px 0;border-bottom:1px solid var(--line)}
body .patrow .nm{font-weight:500;min-width:0}
body .patrow .nm small{display:block;font-weight:400;font-size:12px;color:var(--muted)}
body .patrow .pp,body .patrow .pb{text-align:right;font-family:var(--fm);font-size:14px;white-space:nowrap}
body .patrow .pb{font-family:var(--fb,inherit)}
body .patrow .pp small,body .patrow .pb small{display:block;font-family:inherit;font-size:11.5px;color:var(--muted);white-space:normal}
body .patrow .pb .neg,body .patrow .pp .neg{color:var(--red)}
body .patprof{flex-wrap:wrap;margin:6px 0 10px}
@media(max-width:640px){body .pathead{display:none}body .patrow{grid-template-columns:28px minmax(0,1fr) auto;grid-template-areas:"i n p" "i t b"}body .patrow>.ii{grid-area:i;align-self:start}body .patrow .nm{grid-area:n}body .patrow .pp{grid-area:p}body .patrow .mkrange{grid-area:t}body .patrow .pb{grid-area:b}}
body .fliphead,body .fliprow{display:grid;grid-template-columns:28px minmax(0,1.4fr) minmax(80px,auto) minmax(90px,auto) minmax(96px,auto);gap:12px;align-items:center}
body .fliphead{padding:6px 0;border-bottom:1px solid var(--line);font-size:12px;color:var(--muted)}
body .fliphead span:first-child{grid-column:1/3}
body .fliphead span:not(:first-child){text-align:right}
body .fliprow{padding:9px 0;border-bottom:1px solid var(--line)}
body .fliprow .nm{font-weight:500;min-width:0}
body .fliprow .nm small{display:block;font-weight:400;font-size:12px;color:var(--muted)}
body .fliprow .fl{text-align:right;font-family:var(--fm);font-size:14px;white-space:nowrap}
body .fliprow .fp small{display:block;font-family:inherit;font-size:11.5px;color:var(--muted)}
body .flipbar{margin:10px 0 0}
@media(max-width:640px){body .fliphead{display:none}body .fliprow{grid-template-columns:28px minmax(0,1fr) auto;grid-template-areas:"i n p" "i a b"}body .fliprow>.ii{grid-area:i;align-self:start}body .fliprow .nm{grid-area:n}body .fliprow .fp{grid-area:p}body .fliprow .fl:nth-of-type(2){grid-area:a;text-align:left}body .fliprow .fl:nth-of-type(3){grid-area:b}}
/* Market tab */
body .crrows .crrow.extra{display:none}
body .crrows.all .crrow.extra{display:block}
body .crhead,body .crrow>summary{display:grid;grid-template-columns:28px minmax(0,1fr) minmax(76px,auto) minmax(76px,auto) minmax(96px,auto);gap:12px;align-items:center}
body .crhead{padding:6px 0;border-bottom:1px solid var(--line);font-size:12px;color:var(--muted)}
body .crhead span:first-child{grid-column:1/3}
body .crhead span:not(:first-child){text-align:right}
body details.crrow{background:none;border:0;border-bottom:1px solid var(--line);border-radius:0;margin:0;overflow:visible}
body .crrow>summary::after{content:none}
body .crrow>summary{min-height:0;font-weight:400}
body details.crrow[open]{background:color-mix(in srgb,var(--gold) 5%,transparent)}
body .crrow:last-of-type{border-bottom:0}
body .crrow>summary{padding:10px 0;cursor:pointer;list-style:none}
body .crrow>summary::-webkit-details-marker{display:none}
body .crrow>summary:hover .nm{color:var(--gold2)}
body .crrow>summary:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
body .crrow .nm{font-weight:500;min-width:0}
body .crrow .nm small{display:block;font-weight:400;font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
body .crrow .nm small.rn{color:var(--ink2)}
body .crrow .crc,body .crrow .crs,body .crrow .crp{text-align:right;font-family:var(--fm);font-size:14px;white-space:nowrap}
body .crrow .crp{font-weight:500}
body .crrow .crp small{display:block;font-family:var(--fb,inherit);font-weight:400;font-size:11.5px;color:var(--muted)}
body .crrow .crp small.pd{color:var(--gold2)}
body .crrow .crp.neg{color:#e2858b}
body .crrow .crcd{display:inline-block;margin-left:8px;vertical-align:2px;font-size:10px;padding:1px 6px;color:var(--gold2);border-color:color-mix(in srgb,var(--gold) 55%,transparent);letter-spacing:.06em}
body .crdet{padding:0 0 12px 40px;font-size:13px;color:var(--ink2)}
body .crdet ul{list-style:none;margin:0 0 6px;padding:0;display:grid;gap:4px;max-width:420px}
body .crdet li{display:grid;grid-template-columns:22px 1fr auto;gap:8px;align-items:center}
body .crdet li .ii{width:22px;height:22px}
body .crdet li .v{font-family:var(--fm);font-size:12.5px}
body .crdet p{margin:0;color:var(--muted)}
body .crmore{margin:8px 0 6px;background:none;border:1px solid var(--line2);color:var(--ink2);font:500 13px inherit;padding:6px 12px;border-radius:3px;cursor:pointer}
body .crmore:hover{border-color:var(--gold);color:var(--gold2)}
@media(min-width:1280px){body .crgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:640px){
  body .crhead{display:none}
  body .crrow>summary{grid-template-columns:28px minmax(0,1fr) auto;grid-template-areas:"i n p" "i c s";row-gap:4px}
  body .crrow>summary>.ii{grid-area:i;align-self:start}
  body .crrow>summary>.nm{grid-area:n}
  body .crrow>summary>.crp{grid-area:p}
  body .crrow>summary>.crc{grid-area:c;text-align:left;font-size:12.5px;color:var(--muted)}
  body .crrow>summary>.crc::before{content:"Cost "}
  body .crrow>summary>.crs{grid-area:s;font-size:12.5px;color:var(--muted)}
  body .crrow>summary>.crs::before{content:"Sells "}
  body .crdet{padding-left:0}
}
body #market .mkintro{max-width:72ch}
body .mklegend{list-style:none;padding:0;margin:14px 0 6px;display:flex;flex-wrap:wrap;gap:8px 22px;font-size:14px;color:var(--ink2)}
body .mklegend li{display:flex;align-items:center;gap:8px}
body .mknote{font-size:13.5px;margin:6px 0 0}
body .mknote:empty{display:none}
body .mkgrid{display:grid;gap:14px;margin-top:18px}
body .mkcard{background:var(--s1);border:1px solid var(--line);border-radius:4px;padding:14px 16px 6px;min-width:0}
body .mkcard h3{display:flex;align-items:center;gap:10px;margin:0 0 6px}
body .mkcard h3 .pimg{width:30px;height:30px}
body .mkhead,body .mkrow{display:grid;grid-template-columns:28px minmax(0,1.3fr) minmax(88px,.8fr) minmax(0,1.2fr) 74px;gap:12px;align-items:center}
body .mkhead{padding:6px 0;border-bottom:1px solid var(--line);font-size:12px;color:var(--muted)}
body .mkhead span:first-child{grid-column:1/3}
body .mkhead span:nth-child(2){text-align:right}
body .mkrow{padding:9px 0;border-bottom:1px solid var(--line)}
body .mkrow:last-child{border-bottom:0}
body .mkrow .nm{font-weight:500;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
body .mkrow small{display:block;font-weight:400;font-size:12px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
body .mkrow .mkp{text-align:right;font-family:var(--fm);font-size:14px;white-space:nowrap}
body .mkrow .mkp small{font-family:inherit;font-size:11.5px}
body .mkrange{display:flex;flex-direction:column;align-items:flex-start;gap:2px;min-width:0;color:var(--muted)}
body .mkrange small{font-family:var(--fm);font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
body .spark{display:block;overflow:visible}
body .mkrange small.wk{font-family:inherit;font-size:11.5px}
body .mkrange small.wk.up{color:#d7b45a}
body .mkrange small.wk.dn{color:var(--gold2)}
body .spark path{fill:none;stroke:var(--gold2);stroke-width:1.6;stroke-linejoin:round;stroke-linecap:round;opacity:.85}
body .spark circle{fill:var(--ink);stroke:var(--s1);stroke-width:2}
body .spark circle.sell{fill:#d7b45a}
body .spark circle.hold{fill:var(--gold2)}
body .mkrange.none{font-family:inherit;font-size:12px}
body .tt.sell{color:#d7b45a;border-color:rgba(215,180,90,.55)}
body .tt.hold{color:var(--gold2);border-color:color-mix(in srgb,var(--gold) 60%,transparent)}
body .mkt-tag{justify-self:end}
body .mkt-tag .tt,body .mklegend .tt{font-size:11px;padding:2px 8px;white-space:nowrap}
@media(min-width:1100px){body .mkgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:640px){
  body .mkhead{display:none}
  body .mkrow{grid-template-columns:28px minmax(0,1fr) auto;grid-template-areas:"i n p" "i r t";row-gap:6px}
  body .mkrow>.ii{grid-area:i;align-self:start}
  body .mkrow .nm{grid-area:n}
  body .mkrow .mkp{grid-area:p}
  body .mkrow .mkrange{grid-area:r}
  body .mkrow .mkt-tag{grid-area:t}
}
body .dash{display:grid;gap:14px;margin:18px 0 26px}
@media(min-width:760px){body .dash.two{grid-template-columns:repeat(2,minmax(0,1fr))!important}}
body .tabs[hidden],body header.hero[hidden]{display:none!important}
body .dash .dpanel{background:var(--s1);border:1px solid var(--line);border-radius:4px;padding:16px 18px;margin:0;min-width:0}
body .dash .dpanel h3{margin:0 0 4px}
body .dash .dnote{font-size:12.5px;margin:0 0 6px;min-height:2.6em}
body .dash .dlist{grid-template-columns:1fr!important;gap:0}
body .dash .dlist li{grid-template-columns:auto minmax(0,1fr) auto;gap:1px 12px;padding:9px 0!important}
body .dash .dlist li>.ii,body .dash .dlist li>.pimg{grid-row:span 2}
body .dash .dlist .nm{grid-column:2;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:500}
body .dash .dlist a.nm{color:var(--ink);text-decoration:none}
body .dash .dlist a.nm:hover{color:var(--gold2)}
body .dash .dlist .dp{grid-column:3;text-align:right;color:var(--ink);font-size:14px;white-space:nowrap}
body .dash .dlist .du{grid-column:2;font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
body .dash .dlist .tt{grid-column:3;justify-self:end;font-size:10px;padding:1px 6px}
@media(min-width:760px){body .dash{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:1280px){body .dash{grid-template-columns:repeat(4,minmax(0,1fr))}}
body .deals{background:var(--s1);border:1px solid var(--line);border-radius:4px;padding:16px 18px;margin:18px 0}
body .deals h3{margin-top:0}
body .dlist{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:2px}
body .dlist li{border-radius:0;background:none;flex-wrap:nowrap;display:grid;grid-template-columns:auto 1fr auto;gap:2px 12px;align-items:center;padding:10px 0!important;border-top:1px solid var(--line)}
body .dlist li .ii{grid-row:span 2}
body .dlist li b{font-weight:500}
body .dlist .dp{grid-column:2;color:var(--ink2);font-size:13.5px}
body .dlist .du{grid-column:2/-1;font-size:12.5px}
body .tt{font:600 11px var(--fd);letter-spacing:.1em;text-transform:uppercase;padding:2px 8px;border-radius:3px;border:1px solid var(--line2);color:var(--muted);white-space:nowrap}
body .tt.lo{color:var(--gold2);border-color:color-mix(in srgb,var(--gold) 60%,transparent)}
body .tt.hi{color:var(--red);border-color:color-mix(in srgb,var(--red) 50%,transparent)}
body .tt.mid{color:var(--muted)}
.spark{color:var(--green);vertical-align:middle;margin-right:8px}

/* profession header */
body .phead{background:var(--bg)!important;border-bottom:1px solid var(--line);padding:clamp(20px,4vw,40px) max(4.5vw,16px) 22px}
body .phead .wm{opacity:.05!important;color:var(--gold)}
body .phead::before,body .phead::after{opacity:.18!important}
body .sec-head{border-bottom:0;padding-bottom:0;display:block}
body .sec-head h2{font-size:clamp(36px,9.5vw,76px);margin-bottom:6px}
body .sec-head>span{display:block;color:var(--ink2);font-size:15px}
body .sec-head>span br{display:none}
body .sec-head .brname,body .sec-head [data-total]{color:var(--gold2)}
body .sec-head .mktchip{display:block;color:var(--muted);font-size:13.5px;margin-top:2px}
body .sec-head .feeline{display:block;color:var(--muted);font-size:13.5px}
body .brk{display:flex;flex-wrap:wrap;gap:0;margin-top:18px}
body .brk .opt{border-radius:0;border:1px solid var(--line2);border-right-width:0;background:var(--s1);color:var(--ink2);min-height:44px;padding:0 16px;font:600 16px var(--fd);letter-spacing:.06em}
body .brk .opt:first-of-type{border-radius:6px 0 0 6px}
body .brk .opt:nth-of-type(4){border-right-width:1px;border-radius:0 6px 6px 0}
body .brk .opt[aria-pressed=true]{background:var(--gold);color:var(--on);border-color:var(--gold);box-shadow:var(--glow)}
body .brk .brhint{flex-basis:100%;margin-top:8px}
body .skillbox{background:var(--s1)!important;border:1px solid var(--line);border-radius:6px;margin-top:14px;display:flex;flex-wrap:wrap;align-items:center;gap:10px 12px;padding:12px 14px}
body .skillbox label{font:600 14px var(--fd);letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
body .skillbox input{width:90px;min-height:42px;border-radius:6px;border:1px solid var(--line2);background:var(--bg)!important;color:var(--ink)!important;font:500 18px var(--fm);padding:0 12px}
body .skillbox .skstat{flex-basis:100%;margin:0}
body .opt.sm,body button.copy{border-radius:6px;border:1px solid var(--line2);background:var(--s2);color:var(--ink2);font:600 14px var(--fd);letter-spacing:.08em;text-transform:uppercase;min-height:40px;padding:0 14px}
body button.copy:not(.alt){border-color:var(--gold);color:var(--gold2);background:transparent}
body .pbody{background:var(--bg)}
body .pbody h3{border-bottom:1px solid var(--line);padding-bottom:8px}

/* sell what you make */
.sellcard{background:var(--s1);border:1px solid var(--line);border-left:4px solid var(--green);border-radius:4px;padding:14px 16px;margin:0 0 8px}
.sellcard:has(.sellwhere:empty){display:none}
.sellcard h3{margin:0 0 4px!important;border:0!important;padding:0!important;font-size:20px}
.sellcard .netline{margin:0 0 8px;color:var(--ink2);font-size:14px}
body .sellwhere{display:grid!important;max-width:none!important;gap:0;font-size:14px;color:var(--ink)}
.sl-row{display:grid;grid-template-columns:auto minmax(0,1fr) auto auto;gap:4px 14px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}
.sl-row .ii{grid-row:span 2}
.sl-row .nm{font-weight:500;overflow-wrap:anywhere}
.sl-row .qy{color:var(--muted);font:500 13px var(--fm);margin-left:6px}
.sl-v{display:flex;flex-direction:column;align-items:flex-end;font-size:14px}
.sl-v .lab{font:600 10.5px var(--fd);letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.sl-v.best b,.sl-v.best span.v{color:var(--green)}
.sl-v b{font-weight:500}
.sl-meta{grid-column:2/-1;display:flex;flex-wrap:wrap;gap:4px 10px;font-size:12px}
body .sellwhere .pace{color:var(--muted);font-size:12px}body .sellwhere .pace.slow,body .sellwhere .few{color:var(--gold2);font-size:12px}

/* shopping lists: item rows */
body table.shop thead{display:none}
body table.shop,body table.shop tbody{display:block}
body table.shop tr{display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"it pr" "qt tr";gap:2px 12px;padding:10px 0;border-bottom:1px solid var(--line)}
body table.shop tr[hidden]{display:none}
body table.shop td{border:0;padding:0!important;display:block}
body table.shop td::before{content:none!important}
body table.shop td:nth-child(1){grid-area:it;display:flex;align-items:center;gap:10px;font-weight:500}
body table.shop td.qty{grid-area:qt;text-align:left;padding-left:38px!important;color:var(--muted);font-size:13px}
body table.shop td.qty::after{content:" needed"}
body table.shop td[data-item]{grid-area:pr;font-size:15px;text-align:right}
body table.shop td.trend{grid-area:tr;text-align:right;display:flex;align-items:center;justify-content:flex-end}
body table.shop.vend tr{grid-template-areas:"it pr" "qt qt"}

/* steps: a card per step */
body table.steps thead{display:none}
body table.steps,body table.steps tbody{display:block}
body table.steps tr{display:grid;grid-template-columns:68px minmax(0,1fr);grid-template-areas:"sk rc" "sk ct" "sk mt";gap:2px 14px;padding:12px 0;border-bottom:1px solid var(--line)}
body table.steps tr[hidden]{display:none}
body table.steps td{border:0;padding:0!important;display:block;background:none}
body table.steps td::before{content:none!important}
body table.steps tr>td:nth-child(1){grid-area:sk;font:500 15px var(--fm);color:var(--gold2);padding-top:3px!important}
body table.steps tr>td:nth-child(2){grid-area:rc;display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;font-weight:500;font-size:15.5px}
body table.steps tr>td:nth-child(2) .nm{flex:1 1 60%;min-width:0}
body table.steps tr>td:nth-child(3){grid-area:ct;text-align:left;color:var(--muted);font:500 13px var(--fm)}
body table.steps tr>td:nth-child(3)::after{content:" crafts"}
body table.steps tr>td:nth-child(4){grid-area:mt;color:var(--ink2);font-size:14px}
body table.steps tr.train,body table.steps tr.legacy,body table.steps tr.note{grid-template-areas:"sk rc";background:none}
body table.steps tr.train>td:nth-child(2),body table.steps tr.legacy>td:nth-child(2),body table.steps tr.note>td:nth-child(2){font-weight:400;display:block;font-size:14.5px;color:var(--ink2)}
body table.steps tr.train{border-left:3px solid var(--gold);padding-left:12px;background:color-mix(in srgb,var(--gold) 7%,transparent)}
body table.steps tr.legacy{border-left:3px solid var(--green);padding-left:12px;background:color-mix(in srgb,var(--green) 7%,transparent)}
body table.steps tr.legacy b,body table.steps tr.train b{color:var(--ink)}
body table.steps tr.note>td:nth-child(2){color:var(--muted)}
body .keep,body .rcp,body .anvil{background:var(--s3);border:1px solid var(--line2);color:var(--ink2);font:600 11px var(--fd);letter-spacing:.1em;text-transform:uppercase;border-radius:3px;padding:2px 7px;margin:0}
body .keep{color:var(--green)}body .rcp{color:var(--blue)}body .anvil{color:var(--muted)}
body .star{color:var(--gold)}

body .addon .dl{background:var(--gold)!important;color:var(--on)!important;border-radius:6px!important;font:700 16px var(--fd)!important;letter-spacing:.08em;text-transform:uppercase}
body .addon .dl small,body .addon .dl span{color:#2a1a47!important}
body .addon .tag{font:600 13px var(--fd);letter-spacing:.14em;text-transform:uppercase;color:var(--gold)}
/* profession icons from the game */
.pimg{width:28px;height:28px;flex:none;border:1px solid var(--line2);border-radius:4px;vertical-align:middle;object-fit:cover}
body .tabs a .pimg{width:22px;height:22px;margin-right:8px;border-radius:3px;filter:saturate(.85) brightness(.85)}
body .tabs a[aria-selected=true] .pimg{filter:none;border-color:var(--gold);box-shadow:var(--glow)}
body table.ovw .plink .pimg{width:34px;height:34px;border-color:var(--gold)}
body .sec-head h2{display:flex;align-items:center;gap:14px}
body .sec-head h2 .pimg.lg{width:52px;height:52px;border:2px solid var(--gold);border-radius:6px;box-shadow:var(--glow)}
/* wide screens: use the room */
@media(min-width:1100px){
  body .hero.photo .wrap>div{max-width:none;display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);column-gap:clamp(32px,4vw,72px);align-items:start}
  body .hero.photo .wrap>div>*{grid-column:1}
  body .hero.photo .wrap>div>.herocta{justify-self:start}
  body .hero.photo .wrap>div>.facts{grid-column:2;grid-row:1/span 4;align-self:center;margin:0;grid-template-columns:1fr 1fr}
  body .hero .facts>span{padding:22px 24px;border-bottom:1px solid var(--line2)}
  body .hero .facts>span:nth-child(2){border-right:0}
  body .hero .facts>span:nth-child(3){grid-column:1/-1;border-bottom:0;border-right:0}
  body .hero .facts b{font-size:clamp(30px,2.4vw,44px)}
  body .hero h1{font-size:clamp(56px,5vw,88px)}
  body #costs .wrap>p{max-width:80ch}
  body .dlist{grid-template-columns:repeat(2,minmax(0,1fr));column-gap:32px}
  body .sellwhere{grid-template-columns:repeat(2,minmax(0,1fr));column-gap:32px}
}
@media(min-width:1280px){
  body table.ovw tbody{grid-template-columns:repeat(3,minmax(0,1fr))}
  body table.steps tbody{display:block;column-count:2;column-gap:40px}
  body table.steps tr{break-inside:avoid}
}
@media(min-width:1700px){body .dlist{grid-template-columns:repeat(3,minmax(0,1fr))}body .sellwhere{grid-template-columns:repeat(3,minmax(0,1fr))}}
/* trainers and other tables keep a simple stacked look */
body table.trainers td{font-size:14px}
body .addon,body #notes,body #ench-macros{background:var(--bg)!important}
body .addon .wrap>*{color:var(--ink2)}
body pre,body code{background:var(--code);color:var(--ink2)}
body input,body select,body textarea{color-scheme:dark}
@media(max-width:900px){body .tabs{top:var(--tbh,57px);position:sticky}}
</style>'''

JS = r'''<script>
(function(){
  // Item tooltips: hover an item's icon or name (tap the icon on a phone) for its in-game tooltip,
  // from Blizzard's Forever item data (data/item_tips.json, loaded the first time it's needed).
  (function(){
    let tips=null,loading=null,box=null,cur=null;
    const load=()=>loading||(loading=fetch('data/item_tips.json').then(r=>r.ok?r.json():{}).then(j=>tips=j).catch(()=>tips={}));
    const qcol={POOR:'q-p',COMMON:'q-c',UNCOMMON:'q-u',RARE:'q-r',EPIC:'q-e',LEGENDARY:'q-l'};
    const esc=t=>String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;');
    const coin=c=>{const g=Math.floor(c/10000),sv=Math.floor(c%10000/100),cp=c%100;return (g?g+'g ':'')+(sv||g?sv+'s ':'')+cp+'c'};
    const idOf=img=>{const m=/icons\/items\/(\d+)\.jpg/.exec(img&&img.getAttribute('src')||'');return m?m[1]:null};
    const find=el=>{
      if(!el||!el.closest)return null;
      if(el.matches('img.ii'))return el;
      const t=el.closest('.nm,[data-item],.sl-name,td.item,.dlist b');if(!t)return null;
      const row=t.closest('li,tr,.mkrow,summary,.sl-row')||t.parentElement;
      return row&&row.querySelector('img.ii');
    };
    const place=(x,y)=>{if(!box)return;const r=box.getBoundingClientRect(),W=innerWidth,H=innerHeight;let l=x+16,t=y+16;if(l+r.width>W-8)l=Math.max(8,x-16-r.width);if(t+r.height>H-8)t=Math.max(8,y-16-r.height);box.style.left=l+'px';box.style.top=t+'px'};
    const show=(img,x,y)=>{
      const id=idOf(img);if(!id)return hide();cur=id;
      load().then(()=>{
        if(cur!==id)return;const d=tips&&tips[id];if(!d)return hide();
        if(!box){box=document.createElement('div');box.className='itip';box.setAttribute('role','tooltip');document.body.appendChild(box)}
        const block=([nm,q,L],sell)=>'<b class="'+(qcol[q]||'q-c')+'">'+esc(nm)+'</b>'+L.map(([t,k])=>{
          if(k==='$')return sell?'<div class="sp">Sell price: <span class="mv-g">'+coin(t)+'</span></div>':'';
          const parts=String(t).split('\t');
          return '<div class="'+(k==='g'?'g':k==='y'?'y':k==='d'?'d':'')+(parts.length>1?' two':'')+'">'+parts.map(esc).map(x=>'<span>'+x+'</span>').join('')+'</div>'}).join('');
        // patterns: the item it makes and its materials, below the pattern's own lines, as in the game
        const x=d[3]||{},made=x.makes&&tips[x.makes];
        box.innerHTML=block(d,true)+(made?'<div class="mk">'+block(made,false)+'</div>':'')
          +(x.reagents&&x.reagents.length?'<div class="rg">Requires '+x.reagents.map(([n,c])=>esc(n)+(c>1?' ('+c+')':'')).join(', ')+'</div>':'');
        box.hidden=false;place(x,y);
      });
    };
    const hide=()=>{cur=null;if(box)box.hidden=true};
    document.addEventListener('pointerover',e=>{if(e.pointerType==='touch')return;const img=find(e.target);if(img)show(img,e.clientX,e.clientY);else if(cur)hide()});
    document.addEventListener('pointermove',e=>{if(cur&&e.pointerType!=='touch')place(e.clientX,e.clientY)});
    document.addEventListener('click',e=>{
      // phones: tap an item icon for its tooltip, tap anywhere else to close
      if(e.pointerType==='mouse')return;
      const img=e.target.closest&&e.target.closest('img.ii');
      if(img&&idOf(img)){e.preventDefault();e.stopPropagation();if(cur===idOf(img))hide();else{const r=img.getBoundingClientRect();show(img,r.left,r.bottom)}}
      else if(cur)hide();
    },true);
    addEventListener('scroll',()=>{if(cur&&matchMedia('(hover:none)').matches)hide()},{passive:true});
    document.addEventListener('keydown',e=>{if(e.key==='Escape')hide()});
  })();
  // The top bar is taller on phones (sections get their own row): keep sticky things below it
  const tbh=()=>{const t=document.querySelector('.topbar');if(t)document.documentElement.style.setProperty('--tbh',t.offsetHeight+'px')};
  addEventListener('resize',tbh);addEventListener('DOMContentLoaded',tbh);
  // Money: gold amounts in gold, silver in silver, copper in copper (like the addon), wherever prices are written.
  const SEL='.patrow .pp,.patrow .pb,.fliprow .fl,.mkrow small.best,.crmodenote,.crc,.crs,.crp,.crdet,.mkp,.mkrange,.dlist .du,table.ovw td,[data-bt],[data-all],[data-total],[data-alltotal],[data-mainall],td[data-item],.sellwhere,.dp,#f-cheap,#f-all,[data-net],.netline,.feeline,.nextpt,.vend td.n';
  const RX=/(\d+)([gsc])(?![a-z])/g;
  let busy=false;
  function paint(root){
    busy=true;
    for(const el of (root.matches&&root.matches(SEL)?[root]:[]).concat([...root.querySelectorAll(SEL)])){
      const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);const nodes=[];let n;
      while((n=w.nextNode()))if(!n.parentElement.closest('.mu,.mv')&&/\d[gsc](?![a-z])/.test(n.nodeValue))nodes.push(n);
      for(const t of nodes){const f=document.createDocumentFragment();let last=0;const s=t.nodeValue;RX.lastIndex=0;let m;
        while((m=RX.exec(s))){f.append(s.slice(last,m.index));const v=document.createElement('span');v.className='mv mv-'+m[2];v.textContent=m[1];const u=document.createElement('span');u.className='mu mu-'+m[2];u.textContent=m[2];v.append(u);f.append(v);last=m.index+m[0].length}
        f.append(s.slice(last));t.replaceWith(f)}
    }
    busy=false;
  }
  let q=false;
  const mo=new MutationObserver(()=>{if(busy||q)return;q=true;requestAnimationFrame(()=>{q=false;paint(document.body)})});
  window.addEventListener('DOMContentLoaded',()=>{paint(document.body);mo.observe(document.body,{subtree:true,childList:true,characterData:true})});

  // Market sheet: the faction / region / ruleset / city choices live in a sheet opened from the top bar.
  const sheet=document.getElementById('mktsheet'),btns=[...document.querySelectorAll('.mktbtn')];let btn=btns[0];
  const RN={PvE:'Normal',PvP:'PvP',RP:'RP',RPPvP:'RP-PvP'};
  function label(){
    const r=document.querySelector('.sheet [data-region][aria-pressed=true]'),u=document.querySelector('.sheet [data-rule][aria-pressed=true]'),f=document.querySelector('.sheet [data-fac][aria-pressed=true]');
    const lb=document.querySelector('.locbtn'),rb=document.querySelector('.rulebtn');if(!lb||!rb)return;
    const horde=!!f&&f.dataset.fac==='horde';
    lb.querySelector('.mktlbl').textContent=(r?r.dataset.region:'US');lb.classList.toggle('horde',horde);
    lb.title=(r?r.dataset.region:'US')+' · '+(horde?'Horde':'Alliance')+'. Tap to change region, faction or city.';
    rb.querySelector('.mktlbl').textContent=u?RN[u.dataset.rule]:'Normal';rb.title='Ruleset: '+(u?RN[u.dataset.rule]:'Normal')+'. Tap to change.';
  }
  const qm=document.getElementById('q-mkt'),st=document.getElementById('sheet-t');
  function open(e){btn=e&&e.currentTarget||btns[0];const mode=btn.dataset.sheet||'loc';
    sheet.classList.toggle('m-loc',mode==='loc');sheet.classList.toggle('m-rule',mode==='rule');
    if(st)st.textContent=mode==='rule'?'Your ruleset':'Your location';if(qm)qm.textContent=mode==='rule'?'Which ruleset are your realms?':'Which region do you play in?';
    sheet.hidden=false;btn.setAttribute('aria-expanded','true');document.body.style.overflow='hidden';const p=[...sheet.querySelectorAll('[aria-pressed=true]')].find(x=>x.offsetParent);if(p)p.focus()}
  function close(){sheet.hidden=true;btn.setAttribute('aria-expanded','false');document.body.style.overflow='';btn.focus()}
  if(btns.length&&sheet){
    for(const b of btns)b.addEventListener('click',open);
    sheet.addEventListener('click',e=>{if(e.target.closest('[data-close]'))close();else setTimeout(label,0)});
    document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!sheet.hidden)close()});
    window.addEventListener('DOMContentLoaded',()=>setTimeout(label,0));setTimeout(label,300);
  }
})();
</script>'''
