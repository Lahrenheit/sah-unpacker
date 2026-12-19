# -*- coding: utf-8 -*-
"""Pagina web del servidor: base de datos navegable de items, monstruos, sets y misiones.

export(sah, carpeta) escribe index.html (pagina y buscador), data.js (los datos) e icons\\*.png. Se sube la carpeta
tal cual a la web (no necesita servidor ni base: es HTML estatico). Con la carpeta del servidor (.svmap) dice donde
aparece cada monstruo y, con la base, que tira cada monstruo y con que chance."""
import json
import os
import re

from .i18n import tr
from .sdata.schema import show

STAT_KEYS = ("Str", "Dex", "Rec", "Int", "Wis", "Luc", "Hp", "Sp", "Mp")


def _s(v):
    return show(v).strip() if v is not None else ""


def _ok(name):
    return bool(name) and not name.startswith("?")


def _iid(t, tid):
    return int(t) * 1000 + int(tid)


def _classes(r):
    from .sdata.views import CLASS_FIELDS, CLASS_KEYS
    c = int(r.get("Country") or 0)
    sides = ["light"] if c in (0, 1, 2) else ["dark"] if c in (3, 4, 5) else ["light", "dark"]
    have = [i for i, f in enumerate(CLASS_FIELDS) if r.get(f)]
    if len(have) == len(CLASS_FIELDS):
        return ""
    return ", ".join(" / ".join(tr(CLASS_KEYS[s][i]) for s in sides) for i in have)


def _faction(r):
    c = int(r.get("Country") or 0)
    return "L" if c in (0, 1, 2) else "D" if c in (3, 4, 5) else ""


def collect(sah, gm=None, map_folder=None, progress=None, icons=True, rankings=True, top=50):
    """Arma los datos (dict) y las imagenes de iconos {nombre: png}."""
    from .clientcheck import load_docs
    from .sdata.views import ITEM_PAGES
    from .sdata.forms import MOB_ELEMENTS
    say = progress or (lambda *_a: None)
    docs = {p.rsplit("\\", 1)[-1].lower(): d for p, d in load_docs(sah)}
    out = {"items": [], "mobs": [], "sets": [], "quests": [], "pages": [], "maps": map_folder is not None}
    pngs = {}
    prov = None
    if icons:
        from .sdata.icons import IconProvider
        prov = IconProvider(sah)
    # items
    say(tr("we_step_items"))
    items, by_id = docs.get("item.sdata"), {}
    if items is not None:
        pages = [(title, pred) for title, pred in ITEM_PAGES]
        out["pages"] = [t for t, _p in pages]
        for _m, r in items.tables[0].rows:
            name = _s(r.get("Name"))
            if not _ok(name):
                continue
            iid = _iid(r["ItemType"], r["ItemTypeId"])
            icon = ""
            if prov is not None and r.get("Icon"):
                key = "%d_%d" % (r["ItemType"], r["Icon"])
                if key not in pngs:
                    try:
                        pngs[key] = prov.item(r["ItemType"], r["Icon"], 32)
                    except Exception:  # noqa
                        pngs[key] = None
                if pngs[key]:
                    icon = key
            page = next((k for k, (_t, pred) in enumerate(pages) if _safe(pred, r)), -1)
            it = {"id": iid, "n": name, "t": int(r["ItemType"]), "p": page, "lv": int(r.get("MinLevel") or 0),
                  "c": int(r.get("ReqDex") or 0) & 0xFF, "i": icon, "f": _faction(r), "cl": _classes(r),
                  "a": [int(r.get("Attack") or 0), int(r.get("Attack") or 0) + int(r.get("AttackAdd") or 0)],
                  "d": int(r.get("Def") or 0), "r": int(r.get("Resist") or 0),
                  "s": {k: int(r.get(k) or 0) for k in STAT_KEYS if r.get(k)},
                  "sl": int(r.get("Slot") or 0), "b": int(r.get("BuyPrice") or 0), "q": int(r.get("Count") or 1),
                  "x": _s(r.get("Description")).replace("\\n", "\n"), "sold": [], "set": [], "qs": [], "dr": []}
            by_id[iid] = it
            out["items"].append(it)
    # monstruos
    say(tr("we_step_mobs"))
    mobs = {}
    md = docs.get("monster.sdata")
    if md is not None:
        for n, (_m, r) in enumerate(md.tables[0].rows):
            name = _s(r.get("MobName"))
            if not _ok(name):
                continue
            el = int(r.get("Element") or 0)
            mobs[n] = {"id": n, "n": name, "lv": int(r.get("Level") or 0), "hp": int(r.get("Hp") or 0),
                       "e": MOB_ELEMENTS[el] if el < len(MOB_ELEMENTS) else str(el), "m": [], "dr": []}
    if map_folder:
        from .expcurve import load_maps
        for mp, cnt in load_maps(map_folder).items():
            for mob, c in cnt.items():
                if mob in mobs:
                    mobs[mob]["m"].append([mp, c])
    out["mobs"] = [mobs[k] for k in sorted(mobs)]
    if map_folder:
        try:
            out["zones"], out["mapn"] = _world(sah, map_folder, mobs, docs.get("npcquest.sdata"))
        except Exception:  # noqa  (sin .svmap legibles: la pagina sale sin mapas)
            out["zones"], out["mapn"] = [], {}
    # NPC que venden, misiones y sets
    say(tr("we_step_quests"))
    nq = docs.get("npcquest.sdata")
    if nq is not None:
        for tab in nq.tables:
            for _m, r in tab.rows:
                if tab.title == "Quests":
                    q = _quest(r, by_id, mobs)
                    if q:
                        out["quests"].append(q)
                    continue
                for x in r.get("Items") or []:
                    if isinstance(x, dict) and x.get("ItemType"):
                        it = by_id.get(_iid(x["ItemType"], x["ItemTypeId"]))
                        nm = _s(r.get("Name"))
                        if it is not None and nm and nm not in it["sold"]:
                            it["sold"].append(nm)
    sd = docs.get("setitem.sdata")
    if sd is not None:
        for _m, r in sd.tables[0].rows:
            name = _s(r.get("Name"))
            ids = [_iid(x["Type"], x["TypeId"]) for x in r.get("Items") or []
                   if isinstance(x, dict) and x.get("Type") and _iid(x["Type"], x["TypeId"]) in by_id]
            if _ok(name) and ids:
                out["sets"].append({"id": int(r.get("Index") or 0), "n": name, "it": ids})
                for i in ids:
                    by_id[i]["set"].append(name)
    # drops (base)
    if gm is not None:
        say(tr("we_step_drops"))
        try:
            _drops(gm, by_id, mobs)
        except Exception:  # noqa  (sin base o sin permisos: la pagina sale sin drops)
            out["drops_error"] = True
    out["drops"] = gm is not None and not out.get("drops_error")
    out["rank"] = {}
    if gm is not None and rankings:
        say(tr("we_step_rank"))
        try:
            out["rank"] = _rankings(gm, top)
        except Exception:  # noqa  (sin permisos o tablas distintas: sin ranking)
            out["rank"] = {}
    return out, {k: v for k, v in pngs.items() if v}


def _world(sah, map_folder, mobs, npq):
    """Mapas con su rango de nivel, monstruos, a donde se va (portales / Gate-Keepers) y teletransportes."""
    from . import mapnames, mapsetup
    from .svmap import Svmap
    known = mapnames.names(sah)
    sv = {}
    for m, p in mapsetup.svmaps(map_folder).items():
        try:
            with open(p, "rb") as fh:
                sv[m] = Svmap(fh.read())
        except Exception:  # noqa
            pass
    placed = {}
    for m, x in sv.items():
        for n in x.npcs:
            if not n.get("_empty") and n.get("Type") == 2:
                placed.setdefault(n.get("TypeId"), set()).add(m)
    gates = {}
    for t in (npq.tables if npq is not None else []):
        if t.title != "Gate-Keepers":
            continue
        for _m, r in t.rows:
            for tg in r.get("Targets") or []:
                if not tg.get("MapId") and not _s(tg.get("TargetName")).strip():
                    continue
                for m in placed.get(r.get("NpcTypeId"), ()):
                    gates.setdefault(m, []).append([_s(r.get("Name")), int(tg["MapId"]), _s(tg.get("TargetName")),
                                                    int(tg.get("Cost") or 0)])
    zones = []
    for m, x in sorted(sv.items()):
        cnt = {}
        for area in x.monsters:
            for mob, c in area["Mobs"]:
                if mob in mobs and c:
                    cnt[mob] = cnt.get(mob, 0) + c
        lv = [(mobs[k]["lv"], c) for k, c in cnt.items() if mobs[k]["lv"] > 0]
        tot = sum(c for _l, c in lv)
        links = sorted({p["Map"] for p in x.portals if p["Map"] in sv and p["Map"] != m} |
                       {g[1] for g in gates.get(m, []) if g[1] in sv and g[1] != m})
        if not tot and not links and not gates.get(m):
            continue
        zones.append({"id": m, "n": known.get(m) or "%s %d" % (tr("we_map"), m),
                      "lv": int(round(sum(l_ * c for l_, c in lv) / tot)) if tot else 0,
                      "r": [min(l_ for l_, _c in lv), max(l_ for l_, _c in lv)] if lv else [],
                      "mb": [k for k, _c in sorted(cnt.items(), key=lambda kv: -kv[1])[:12]],
                      "to": links, "tp": gates.get(m, [])})
    return zones, {str(m): known[m] for m in sv if m in known}


def _rankings(gm, top=50):
    """Mejores por nivel y por muertes PvP (K1) y gremios, sin personajes borrados ni cuentas de GM."""
    from .gmdb import CHARS, FAMILIES, JOBS, USERS, T
    c = gm.cols(CHARS)
    where = ["1 = 1"]
    if "del" in c:
        where.append("ch.[Del] = 0")
    ucols = gm.cols(USERS)
    gm_filter = []
    if "admin" in ucols:
        gm_filter.append("u.[Admin] = 1")
    if "adminlevel" in ucols:
        gm_filter.append("u.[AdminLevel] > 0")
    if "status" in ucols:
        gm_filter.append("u.[Status] = 16")
    if gm_filter and "useruid" in c:
        where.append("ch.[UserUID] NOT IN (SELECT u.[UserUID] FROM %s u WHERE %s)" % (T(USERS), " OR ".join(gm_filter)))
    w = " AND ".join(where)
    job = "ch.[Job]" if "job" in c else "-1"
    fam = "ch.[Family]" if "family" in c else "-1"
    out = {}
    order = "ch.[Level] DESC" + (", ch.[Exp] DESC" if "exp" in c else "")
    rows = gm.q("SELECT TOP (%d) ch.[CharName], ch.[Level], %s, %s FROM %s ch WHERE %s ORDER BY %s" % (
        top, job, fam, T(CHARS), w, order))[1]
    out["lv"] = [[str(n).strip(), int(lv or 0), JOBS.get(j, ""), FAMILIES.get(f, "")] for n, lv, j, f in rows]
    if "k1" in c:
        rows = gm.q("SELECT TOP (%d) ch.[CharName], ch.[K1], ch.[Level], %s FROM %s ch WHERE %s AND ch.[K1] > 0 "
                    "ORDER BY ch.[K1] DESC" % (top, fam, T(CHARS), w))[1]
        out["pvp"] = [[str(n).strip(), int(k or 0), int(lv or 0), FAMILIES.get(f, "")] for n, k, lv, f in rows]
    guilds = ("PS_GameData", "Guilds")
    if gm.has(guilds, "GuildName"):
        g = gm.cols(guilds)
        pts = "[GuildPoint]" if "guildpoint" in g else "0"
        cnt = "[TotalCount]" if "totalcount" in g else "0"
        gw = " WHERE [Del] = 0" if "del" in g else ""
        rows = gm.q("SELECT TOP (%d) [GuildName], %s, %s FROM %s%s ORDER BY %s DESC, %s DESC" % (
            top, pts, cnt, T(guilds), gw, pts, cnt))[1]
        out["guilds"] = [[str(n).strip(), int(p or 0), int(m or 0)] for n, p, m in rows]
    return out


def _safe(pred, r):
    try:
        return bool(pred(r))
    except Exception:  # noqa
        return False


def _quest(r, by_id, mobs):
    name = _s(r.get("Name"))
    if not _ok(name):
        return None
    rew = []
    exp = money = 0
    for res in (r.get("Results") or [])[:1]:
        if not isinstance(res, dict):
            continue
        exp, money = int(res.get("Exp") or 0), int(res.get("Money") or 0)
        for j in (1, 2, 3):
            if res.get("ItemCount%d" % j) and res.get("ItemType%d" % j):
                iid = _iid(res["ItemType%d" % j], res["ItemTypeId%d" % j])
                rew.append([iid, int(res["ItemCount%d" % j])])
                if iid in by_id:
                    by_id[iid]["qs"].append(name)
    kill = []
    for j in (1, 2):
        m = int(r.get("RequiredMobId%d" % j) or 0)
        if m and r.get("RequiredMobCount%d" % j):
            kill.append([mobs[m]["n"] if m in mobs else "#%d" % m, int(r["RequiredMobCount%d" % j])])
    return {"id": int(r.get("Id") or 0), "n": name, "lv": int(r.get("MinLevel") or 0),
            "mx": int(r.get("MaxLevel") or 0), "x": exp, "g": money, "it": rew, "k": kill}


def _drops(gm, by_id, mobs):
    from .gmdb import DROPS, ITEMS, T, drop_chance
    grades = {}
    for iid, g in gm.q("SELECT [ItemID], [Grade] FROM %s WHERE [Grade] > 0" % T(ITEMS))[1]:
        if int(iid) in by_id:
            grades.setdefault(int(g), []).append(int(iid))
    for mob, slot, grade, rate in gm.q("SELECT [MobID], [ItemOrder], [Grade], [DropRate] FROM %s "
                                       "WHERE [DropRate] > 0 AND [Grade] > 0" % T(DROPS))[1]:
        lst = grades.get(int(grade))
        if not lst or int(mob) not in mobs:
            continue
        p = drop_chance(int(slot), int(rate)) / len(lst) * 100
        for iid in lst:
            mobs[int(mob)]["dr"].append([iid, round(p, 4)])
            by_id[iid]["dr"].append([int(mob), round(p, 4)])
    for m in mobs.values():
        m["dr"] = sorted(m["dr"], key=lambda x: -x[1])[:60]
    for it in by_id.values():
        it["dr"] = sorted(it["dr"], key=lambda x: -x[1])[:30]


def export(folder, data, pngs, title="Shaiya"):
    """Escribe la pagina. Devuelve la ruta de index.html."""
    os.makedirs(os.path.join(folder, "icons"), exist_ok=True)
    for k, png in pngs.items():
        with open(os.path.join(folder, "icons", k + ".png"), "wb") as fh:
            fh.write(png)
    data = dict(data)
    data["title"] = title
    data["ui"] = {k: tr(k) for k in UI_KEYS}
    with open(os.path.join(folder, "data.js"), "w", encoding="utf-8") as fh:
        fh.write("window.SH=")
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write(";\n")
    p = os.path.join(folder, "index.html")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(PAGE.replace("{{TITLE}}", _html(title)).replace("{{LANG}}", _lang()))
    return p


def _html(s):
    return re.sub(r"[<>&\"]", lambda m: {"<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;"}[m.group(0)], s)


def _lang():
    try:
        from .i18n import current
        return current()
    except Exception:  # noqa
        return "es"


UI_KEYS = ("we_items", "we_mobs", "we_sets", "we_quests", "we_search", "we_all", "we_level", "we_attack",
           "we_def", "we_resist", "we_slots", "we_price", "we_stack", "we_classes", "we_sold", "we_sets_in",
           "we_quests_in", "we_drops_from", "we_hp", "we_element", "we_where", "we_drops", "we_chance",
           "we_count", "we_exp", "we_gold", "we_rewards", "we_kill", "we_pieces", "we_none", "we_made",
           "we_light", "we_dark", "we_results", "we_map", "we_rank", "we_rank_lv", "we_rank_pvp", "we_rank_guild",
           "we_kills", "we_points", "we_members", "we_class", "we_race", "we_maps", "we_lv_range", "we_goes",
           "we_teleports", "we_cost", "we_free")

PAGE = r"""<!DOCTYPE html>
<html lang="{{LANG}}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{TITLE}}</title>
<style>
:root{--bg:#14161b;--panel:#1d2028;--line:#2c313c;--text:#e6e3da;--dim:#9a988f;--gold:#d8b45a;--accent:#7fb2ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.45 "Segoe UI",system-ui,sans-serif}
header{display:flex;gap:16px;align-items:center;padding:14px 20px;border-bottom:1px solid var(--line);flex-wrap:wrap}
h1{margin:0;font-size:20px;color:var(--gold);letter-spacing:.5px}
nav button{background:none;border:1px solid var(--line);color:var(--dim);padding:6px 14px;border-radius:4px;cursor:pointer;font:inherit}
nav button.on{color:var(--text);border-color:var(--gold)}
input,select{background:var(--panel);border:1px solid var(--line);color:var(--text);padding:6px 10px;border-radius:4px;font:inherit}
main{display:grid;grid-template-columns:minmax(320px,1fr) minmax(320px,1.2fr);gap:0;height:calc(100vh - 62px)}
#list{overflow:auto;border-right:1px solid var(--line)}#detail{overflow:auto;padding:18px 22px}
.row{display:flex;align-items:center;gap:10px;padding:5px 14px;border-bottom:1px solid #1a1d24;cursor:pointer}
.row:hover,.row.sel{background:#232733}.row img,.ic{width:32px;height:32px;image-rendering:pixelated;background:#0c0d10;border:1px solid #333}
.row .lv{margin-left:auto;color:var(--dim);font-variant-numeric:tabular-nums}
h2{margin:0 0 4px;font-size:19px}.sub{color:var(--dim);margin-bottom:12px}
table{border-collapse:collapse;margin:8px 0 14px}td{padding:3px 14px 3px 0;vertical-align:top}td:first-child{color:var(--dim)}
h3{font-size:13px;text-transform:uppercase;letter-spacing:.8px;color:var(--gold);margin:16px 0 6px}
.desc{white-space:pre-wrap;background:#0f1115;border:1px solid var(--line);padding:10px;border-radius:4px}
a{color:var(--accent);cursor:pointer;text-decoration:none}a:hover{text-decoration:underline}
.chip{display:inline-block;border:1px solid var(--line);border-radius:3px;padding:1px 7px;margin:2px 4px 2px 0;font-size:12px}
footer{position:fixed;right:12px;bottom:6px;color:#555;font-size:11px}
@media(max-width:760px){main{grid-template-columns:1fr;height:auto}#list{max-height:45vh}}
</style></head><body>
<header><h1 id="ttl"></h1><nav id="tabs"></nav><input id="q" type="search"><select id="page"></select>
<span id="cnt" style="color:var(--dim)"></span></header>
<main><div id="list"></div><div id="detail"></div></main><footer id="ft"></footer>
<script src="data.js"></script>
<script>
const D=window.SH,U=D.ui,$=s=>document.querySelector(s);
const COL=["#ffffff","#80ffff","#0080ff","#00ff40","#ffff00","#ff8000","#c8c8ff","#ff00ff","#8000ff","#ff80ff"];
const IT={},MB={};D.items.forEach(i=>IT[i.id]=i);D.mobs.forEach(m=>MB[m.id]=m);
let tab="items",sel=null;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const num=n=>Number(n).toLocaleString();
const icon=i=>i&&i.i?`<img class="ic" src="icons/${i.i}.png" alt="">`:`<span class="ic" style="display:inline-block"></span>`;
const ilink=id=>{const i=IT[id];return i?`<a data-go="items:${id}" style="color:${COL[i.c]||"#fff"}">${esc(i.n)}</a>`:"#"+id};
const mlink=id=>{const m=MB[id];return m?`<a data-go="mobs:${id}">${esc(m.n)}</a> (Lv ${m.lv})`:"#"+id};
const desc=s=>esc(s).replace(/\{c(\d)\}/g,(m,n)=>`<span style="color:${COL[+n]||"#fff"}">`).replace(/\{\/c\}/g,"</span>");
const R=D.rank||{},RK=[["lv",U.we_rank_lv],["pvp",U.we_rank_pvp],["guilds",U.we_rank_guild]].filter(x=>R[x[0]]&&R[x[0]].length).map((x,i)=>({id:i,n:x[1],k:x[0]}));
const ZN=(D.zones||[]).slice().sort((a,b)=>a.lv-b.lv),MN=D.mapn||{},ZB={};ZN.forEach(z=>ZB[z.id]=z);
const mname=id=>MN[id]||(U.we_map+" "+id);const zlink=id=>ZB[id]?`<a data-go="zones:${id}">${esc(mname(id))}</a>`:esc(mname(id));
const TABS={items:[U.we_items,D.items],mobs:[U.we_mobs,D.mobs],sets:[U.we_sets,D.sets],quests:[U.we_quests,D.quests],zones:[U.we_maps,ZN],rank:[U.we_rank,RK]};
$("#ttl").textContent=D.title;document.title=D.title;$("#q").placeholder=U.we_search;$("#ft").textContent=U.we_made;
for(const k in TABS){if(!TABS[k][1].length)continue;const b=document.createElement("button");b.textContent=TABS[k][0];b.dataset.t=k;b.onclick=()=>{tab=k;sel=null;draw()};$("#tabs").append(b)}
$("#page").innerHTML=`<option value="-9">${esc(U.we_all)}</option>`+D.pages.map((p,i)=>`<option value="${i}">${esc(p)}</option>`).join("");
$("#q").oninput=draw;$("#page").onchange=draw;
function rows(){const q=$("#q").value.trim().toLowerCase(),pg=+$("#page").value;let L=TABS[tab][1];
 if(tab==="items"&&pg!==-9)L=L.filter(i=>i.p===pg);
 if(q)L=L.filter(x=>x.n.toLowerCase().includes(q)||String(x.id)===q);return L}
function draw(){document.querySelectorAll("#tabs button").forEach(b=>b.classList.toggle("on",b.dataset.t===tab));
 $("#page").style.display=tab==="items"?"":"none";const L=rows();$("#cnt").textContent=`${num(L.length)} ${U.we_results}`;
 $("#list").innerHTML=L.slice(0,1500).map(x=>`<div class="row${sel===x.id?" sel":""}" data-id="${x.id}">${tab==="items"?icon(x):""}<span style="color:${tab==="items"?(COL[x.c]||"#fff"):"inherit"}">${esc(x.n)}</span><span class="lv">${x.lv!==undefined?"Lv "+x.lv:""}</span></div>`).join("");
 if(sel===null&&L.length)show(L[0].id);else show(sel)}
$("#list").onclick=e=>{const r=e.target.closest(".row");if(r)show(+r.dataset.id,true)};
$("#detail").onclick=e=>{const a=e.target.closest("[data-go]");if(!a)return;const[t,id]=a.dataset.go.split(":");tab=t;$("#q").value="";$("#page").value=-9;sel=+id;draw();
 const r=document.querySelector(`.row[data-id="${id}"]`);if(r)r.scrollIntoView({block:"center"})};
function show(id,mark){sel=id;if(mark)document.querySelectorAll(".row").forEach(r=>r.classList.toggle("sel",+r.dataset.id===id));
 const x=(TABS[tab][1]).find(v=>v.id===id);$("#detail").innerHTML=x?({items:item,mobs:mob,sets:set_,quests:quest,zones:zone,rank:rank})[tab](x):""}
function zone(z){let h=`<h2>${esc(z.n)}</h2><div class="sub">#${z.id}</div>`+tbl([[U.we_lv_range,z.r.length?z.r[0]+" – "+z.r[1]+" ("+z.lv+")":""]]);
 if(z.mb.length)h+=`<h3>${U.we_mobs}</h3>`+z.mb.map(m=>`<div>${mlink(m)}</div>`).join("");
 if(z.to.length)h+=`<h3>${U.we_goes}</h3>`+z.to.map(t=>`<span class="chip">${zlink(t)}</span>`).join("");
 if(z.tp.length)h+=`<h3>${U.we_teleports}</h3>`+tbl(z.tp.map(([n,t,nm,c])=>[esc(n),zlink(t)+(nm?" · "+esc(nm):"")+" — "+(c?num(c)+" "+U.we_gold:U.we_free)]));return h}
function rank(r){const L=R[r.k];let head,rows;
 if(r.k==="lv"){head=["#","",U.we_level,U.we_class,U.we_race];rows=L.map((x,i)=>[i+1,esc(x[0]),x[1],esc(x[2]),esc(x[3])])}
 else if(r.k==="pvp"){head=["#","",U.we_kills,U.we_level,U.we_race];rows=L.map((x,i)=>[i+1,esc(x[0]),num(x[1]),x[2],esc(x[3])])}
 else{head=["#","",U.we_points,U.we_members];rows=L.map((x,i)=>[i+1,esc(x[0]),num(x[1]),x[2]])}
 return`<h2>${esc(r.n)}</h2><table><tr>${head.map(h=>`<td><b>${h}</b></td>`).join("")}</tr>`+rows.map(rw=>"<tr>"+rw.map((c,j)=>`<td${j===1?' style="color:var(--text)"':""}>${c}</td>`).join("")+"</tr>").join("")+"</table>"}
function tbl(rs){return"<table>"+rs.filter(r=>r[1]!==""&&r[1]!==null&&r[1]!==undefined).map(r=>`<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join("")+"</table>"}
function item(i){let h=`<div style="display:flex;gap:12px;align-items:center">${icon(i)}<div><h2 style="color:${COL[i.c]||"#fff"}">${esc(i.n)}</h2><div class="sub">ItemID ${i.id}${i.f?" · "+(i.f==="L"?U.we_light:U.we_dark):""}</div></div></div>`;
 h+=tbl([[U.we_level,i.lv||""],[U.we_classes,esc(i.cl)],[U.we_attack,i.a[1]?(i.a[0]+" – "+i.a[1]):""],[U.we_def,i.d||""],[U.we_resist,i.r||""],
  ...Object.entries(i.s).map(([k,v])=>[k.toUpperCase(),"+"+v]),[U.we_slots,i.sl||""],[U.we_stack,i.q>1?i.q:""],[U.we_price,i.b?num(i.b):""]]);
 if(i.x)h+=`<div class="desc">${desc(i.x)}</div>`;
 if(i.sold.length)h+=`<h3>${U.we_sold}</h3>`+i.sold.map(n=>`<span class="chip">${esc(n)}</span>`).join("");
 if(i.set.length)h+=`<h3>${U.we_sets_in}</h3>`+i.set.map(n=>`<span class="chip">${esc(n)}</span>`).join("");
 if(i.qs.length)h+=`<h3>${U.we_quests_in}</h3>`+i.qs.map(n=>`<span class="chip">${esc(n)}</span>`).join("");
 if(i.dr.length)h+=`<h3>${U.we_drops_from}</h3>`+tbl(i.dr.map(([m,p])=>[mlink(m),p.toFixed(p<0.01?4:2)+"%"]));return h}
function mob(m){let h=`<h2>${esc(m.n)}</h2><div class="sub">MobID ${m.id}</div>`+tbl([[U.we_level,m.lv],[U.we_hp,num(m.hp)],[U.we_element,m.e]]);
 if(m.m.length)h+=`<h3>${U.we_where}</h3>`+tbl(m.m.map(([mp,c])=>[zlink(mp),c+" "+U.we_count]));
 if(m.dr.length)h+=`<h3>${U.we_drops}</h3>`+tbl(m.dr.map(([i,p])=>[ilink(i),p.toFixed(p<0.01?4:2)+"%"]));return h}
function set_(s){return`<h2>${esc(s.n)}</h2><div class="sub">#${s.id}</div><h3>${U.we_pieces}</h3>`+s.it.map(i=>`<div style="display:flex;gap:8px;align-items:center;margin:3px 0">${icon(IT[i])}${ilink(i)}</div>`).join("")}
function quest(q){let h=`<h2>${esc(q.n)}</h2><div class="sub">#${q.id}</div>`+tbl([[U.we_level,q.lv+(q.mx&&q.mx<200?" – "+q.mx:"")],[U.we_exp,q.x?num(q.x):""],[U.we_gold,q.g?num(q.g):""]]);
 if(q.k.length)h+=`<h3>${U.we_kill}</h3>`+tbl(q.k.map(([n,c])=>[esc(n),"× "+c]));
 if(q.it.length)h+=`<h3>${U.we_rewards}</h3>`+tbl(q.it.map(([i,c])=>[ilink(i),"× "+c]));return h}
draw();
</script></body></html>
"""
