# -*- coding: utf-8 -*-
"""Curva de experiencia por mapa: cuantos monstruos hay que matar para subir cada nivel y en que mapa.

Cruza PS_GameDefs.ExpDefs (experiencia por nivel y modo: 0 facil, 1 normal, 2 dificil, 3 ultimate) con la
experiencia de cada monstruo (PS_GameDefs.Mobs.Exp) y donde aparece (areas de los .svmap del servidor). Es una
cuenta aproximada: el servidor aplica su multiplicador, el reparto en grupo y la diferencia de nivel."""
import os

GROW_NAMES = {0: "Easy", 1: "Normal", 2: "Hard", 3: "Ultimate"}


def load_db(gm):
    """(expdefs {grow: {nivel: exp}}, mobs {MobID: (nivel, exp, nombre)})"""
    from .gmdb import MOBS, T
    exp = {}
    for lvl, grow, val in gm.q("SELECT [Level], [Grow], [Exp] FROM [PS_GameDefs].[dbo].[ExpDefs]")[1]:
        exp.setdefault(int(grow or 0), {})[int(lvl)] = int(val or 0)
    name = "[MobName]" if gm.has(MOBS, "MobName") else "''"
    mobs = {int(m): (int(l or 0), int(e or 0), str(n or "").strip())
            for m, l, e, n in gm.q("SELECT [MobID], [Level], [Exp], %s FROM %s" % (name, T(MOBS)))[1]}
    return exp, mobs


def load_maps(folder):
    """{mapa: {MobID: cantidad}} de los .svmap de la carpeta."""
    from .svmap import Svmap
    out = {}
    if not folder or not os.path.isdir(folder):
        return out
    for f in sorted(os.listdir(folder), key=lambda f: (len(f), f)):
        if not f.lower().endswith(".svmap"):
            continue
        try:
            with open(os.path.join(folder, f), "rb") as fh:
                sv = Svmap(fh.read())
        except Exception:  # noqa
            continue
        cnt = {}
        for area in sv.monsters:
            for m, c in area["Mobs"]:
                if m and c:
                    cnt[m] = cnt.get(m, 0) + c
        if cnt:
            out[f[:-6]] = cnt
    return out


def looks_cumulative(table):
    """La tabla acumulada empieza en 0 (nivel 1) y siempre crece."""
    lv = sorted(table)
    if len(lv) < 3:
        return False
    vals = [table[x] for x in lv]
    return vals[0] == 0 and all(b > a for a, b in zip(vals[1:], vals[2:]))


def need(table, lvl, cumulative):
    if cumulative:
        if lvl + 1 not in table or lvl not in table:
            return None
        return max(0, table[lvl + 1] - table[lvl])
    return table.get(lvl)


def curve(table, mobs, maps, cumulative, below=3, above=5):
    """[(nivel, exp_para_subir, mapa, monstruo, exp_por_muerte, muertes, monstruos_en_el_mapa)].
    Por cada nivel: el mapa con monstruos de nivel parecido (nivel-below .. nivel+above) donde se sube con menos
    muertes (promedio de exp pesado por cuantos hay). Sin mapa: (nivel, exp, None, ...)."""
    rows = []
    levels = sorted(table)
    for lvl in levels[:-1] if cumulative else levels:
        n = need(table, lvl, cumulative)
        if not n:
            continue
        best = None
        for mp, cnt in maps.items():
            near = [(m, c) for m, c in cnt.items() if m in mobs and mobs[m][1] > 0
                    and lvl - below <= mobs[m][0] <= lvl + above]
            if not near:
                continue
            tot = sum(c for _m, c in near)
            avg = sum(mobs[m][1] * c for m, c in near) / float(tot)
            top = max(near, key=lambda mc: mc[1])[0]
            kills = n / avg
            if best is None or kills < best[5]:
                best = (lvl, n, mp, "%s (Nv %d)" % (mobs[top][2] or "#%d" % top, mobs[top][0]), round(avg, 1),
                        int(round(kills)), tot)
        rows.append(best or (lvl, n, None, "", 0, None, 0))
    return rows
