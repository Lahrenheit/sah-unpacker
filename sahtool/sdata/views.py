# -*- coding: utf-8 -*-
"""Vistas del editor de SData al estilo GX Studio: pestanas por categoria, nombres de los codigos
y que modelo 3D corresponde a cada item / monstruo. Datos tomados de GX Studio (item_view,
skill_layout, equipment_models, cash_catalog; BSD-3-Clause)."""

FACTIONS = ("Human", "Elf", "Light", "Deatheater", "Vail", "Dark", "All factions")
LIGHT_GEAR = frozenset((16, 17, 18, 20, 21, 66, 67, 68, 70, 71, 72, 73, 74, 76, 77))
DARK_GEAR = frozenset((31, 32, 33, 35, 36, 81, 82, 83, 85, 86, 87, 88, 89, 91, 92))
LIGHT_WEAPONS = frozenset((1, 2, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 19, 45, 46, 49, 51,
                           53, 55, 57, 58, 60, 62, 64, 65, 69, 75))
DARK_WEAPONS = frozenset((3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 34, 47, 48, 50, 52, 54,
                          56, 57, 58, 59, 61, 63, 65, 84, 90))
ACCESSORIES = frozenset((22, 23, 37, 40, 96, 97))
LAPIS = frozenset((30, 95, 98))
CONSUMABLES = frozenset((25, 27, 28, 29, 38, 41, 43, 44, 78, 79, 80, 94, 99, 100, 101, 102, 103))
LIGHT_C, DARK_C = (0, 1, 2, 6), (3, 4, 5, 6)


def _t(r):
    return r.get("ItemType", 0)


def _c(r):
    return r.get("Country", 6)


ITEM_PAGES = (
    ("Light Gears", lambda r: _t(r) in LIGHT_GEAR and _c(r) in LIGHT_C),
    ("Dark Gears", lambda r: _t(r) in DARK_GEAR and _c(r) in DARK_C),
    ("Light Weapons", lambda r: _t(r) in LIGHT_WEAPONS and _c(r) in LIGHT_C),
    ("Dark Weapons", lambda r: _t(r) in DARK_WEAPONS and _c(r) in DARK_C),
    ("Accessories", lambda r: _t(r) in ACCESSORIES),
    ("Lapis", lambda r: _t(r) in LAPIS),
    ("Capes", lambda r: _t(r) in (24, 39)),
    ("Mounts", lambda r: _t(r) == 42),
    ("Consumables", lambda r: _t(r) in CONSUMABLES),
    ("Pets", lambda r: _t(r) == 120),
    ("Wings", lambda r: _t(r) == 121),
    ("Costumes", lambda r: _t(r) == 150),
)


# ------------------------------------------------------------------ filtros de clic derecho en las pestanas
# Las 6 columnas de clase del Item.SData son las mismas para las dos facciones (cambia el nombre de la clase).
CLASS_FIELDS = ("AttackFighter", "DefenseFighter", "PatrolRogue", "ShootRogue", "AttackMage", "DefenseMage")
CLASS_KEYS = {"light": ("cls_fighter", "cls_defender", "cls_ranger", "cls_archer", "cls_mage", "cls_priest"),
              "dark": ("cls_warrior", "cls_guardian", "cls_assassin", "cls_hunter", "cls_pagan", "cls_oracle")}
# raza -> valores de Country que la incluyen (la propia, la de la faccion y "todas")
RACES = {"light": (("race_human", (0, 2, 6)), ("race_elf", (1, 2, 6))),
         "dark": (("race_deatheater", (3, 5, 6)), ("race_vail", (4, 5, 6)))}
MODES = ("mode_easy", "mode_normal", "mode_hard", "mode_ultimate")          # Grow = modo que pide
# partes de armadura: ItemType = base + desplazamiento (casco, armadura, pantalon, guantes, botas)
GEAR_BASES = (16, 66, 72, 31, 81, 87)
GEAR_PARTS = (("part_helm", 0), ("part_armor", 1), ("part_pants", 2), ("part_gloves", 4), ("part_boots", 5))
# tipos de arma: ItemType base y sus variantes de otras calidades (45-65, 69, 84), segun el Item.SData real
WEAPON_KINDS = (("wk_sword1", (1, 45)), ("wk_sword2", (2, 46)), ("wk_axe1", (3, 47)), ("wk_axe2", (4, 48)),
                ("wk_dual", (5, 49, 50)), ("wk_spear", (6, 51, 52)), ("wk_mace", (7, 53, 54)),
                ("wk_hammer", (8, 55, 56)), ("wk_blade", (9, 57)), ("wk_dagger", (10, 58)), ("wk_javelin", (11, 59)),
                ("wk_staff", (12, 60, 61)), ("wk_bow", (13, 62, 63)), ("wk_crossbow", (14, 64)),
                ("wk_claw", (15, 65)), ("wk_shield", (19, 34, 69, 75, 84, 90)))
KIND_TYPES = {k: types for k, types in WEAPON_KINDS}
TAB_SCOPE = {"Light Gears": ("light", True), "Dark Gears": ("dark", True),
             "Light Weapons": ("light", False), "Dark Weapons": ("dark", False)}


def gear_part(item_type):
    for b in GEAR_BASES:
        if 0 <= item_type - b <= 5:
            return item_type - b
    return None


def item_filter_ok(r, flt):
    """flt = {'classes': set de indices 0-5, 'only': bool, 'races': set de tuplas Country,
    'parts': set de desplazamientos, 'mode': int o None}."""
    cls = flt.get("classes")
    if cls:
        on = {i for i, f in enumerate(CLASS_FIELDS) if r.get(f)}
        if not on & cls:
            return False
        if flt.get("only") and on - cls:
            return False
    races = flt.get("races")
    if races and not any(_c(r) in vals for vals in races):
        return False
    parts = flt.get("parts")
    if parts and gear_part(_t(r)) not in parts:
        return False
    wk = flt.get("wkinds")
    if wk and not any(_t(r) in KIND_TYPES[k] for k in wk):
        return False
    mode = flt.get("mode")
    if mode is not None and r.get("Grow", 0) != mode:
        return False
    return True


def item_other(r):
    return not any(p(r) for _, p in ITEM_PAGES)


CASH_BAGS = ("Hidden", "EXP & More", "Buffs", "Character & Fun", "Gear & Upgrades")

SKILL_FAMILIES = {
    0: "None", 1: "Weapon Power Up", 2: "Backpack", 4: "Passive Defense", 5: "Interpretation",
    6: "Potential Defense", 8: "Weapon Mastery", 10: "Defense Power Up", 21: "Unique Hit Attack",
    22: "Multiple Hit Attack", 23: "Eraser", 25: "HP, MP, SP Reduction", 27: "Energy Drain", 41: "Healing",
    42: "Dispel", 43: "Sacrifice", 61: "Periodical Debuff", 62: "Subtracting Debuff", 63: "Flite",
    64: "Stun", 65: "Immobilize", 66: "Sleep", 67: "Prevent Attack", 68: "Remove Attribute", 69: "Taunt",
    72: "Provoke", 74: "Energy Blackhole", 75: "Mental Storm, Confusion", 76: "Soul Menace",
    77: "Mental Storm, Distortion", 81: "Periodical Heal", 82: "Buff, Noss", 83: "Damage Reflection",
    84: "Fire Thorn", 85: "Block Magic Attack", 86: "Block Shooting Attack", 87: "Health Assistant",
    88: "Stealth", 90: "Evolution / Degeneration", 91: "Ability Exchange", 92: "Untouchable", 93: "Detection",
    94: "Elemental Attack", 95: "Elemental Protection", 96: "Dance of Death", 97: "Mass Ambush",
    98: "Etain Shield", 101: "Trap", 102: "Fire Bush", 121: "Resurrection", 122: "Soul Burn",
    123: "Scouting", 125: "Town Portal", 126: "Mental Impact", 1062: "Cure of Goddess",
}
LABELS = {
    ("Item", "Country"): dict(enumerate(FACTIONS)),
    ("Skill", "Country"): dict(enumerate(FACTIONS)),
    ("Skill", "TypeDetail"): SKILL_FAMILIES,
    ("Skill", "TypeShow"): dict(enumerate(("Noss / Other", "Passive", "Basic", "Combat", "Special"))),
    ("Skill", "TypeAttack"): dict(enumerate(("Passive", "Physical", "Shooting", "Magic"))),
    ("Cash", "Bag"): dict(enumerate(CASH_BAGS)),
}
LABELS[("NpcSkill", "TypeDetail")] = SKILL_FAMILIES


def label(kind, field, value):
    m = LABELS.get((kind, field))
    if m is None:
        return None
    try:
        name = m.get(int(value))
    except (TypeError, ValueError):
        return None
    return name


def pages(kind):
    """[(titulo, filtro o None[, orden])] de las pestanas extra de cada tipo de SData. "Grades" (como GX Studio)
    junta los items que caen por grado (los grupos de drop de los monstruos), ordenados por grado."""
    if kind == "Item":
        return list(ITEM_PAGES) + [("Others", item_other),
                                   ("Grades", lambda r: r.get("Grade", 0) > 0,
                                    lambda r: (r.get("Grade", 0), r.get("ItemType", 0), r.get("ItemTypeId", 0)))]
    if kind in ("Skill",):
        return [("Toon Skills", lambda r: r.get("TypeShow", 0) != 0),
                ("Noss Skills", lambda r: r.get("TypeShow", 0) == 0)]
    if kind == "Cash":
        return [(CASH_BAGS[b], (lambda r, b=b: r.get("Bag", 0) == b)) for b in range(1, 5)] + \
               [(CASH_BAGS[0], lambda r: not 1 <= r.get("Bag", 0) <= 4)]
    return []


# ------------------------------------------------------------------ modelos 3D
WEAPON_TYPES = dict(zip(range(1, 16), range(1, 16)))
WEAPON_TYPES.update(zip(range(45, 66), (1, 2, 3, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 10, 11, 12, 12, 13, 13, 14, 15)))
WEAPON_TYPES.update(dict.fromkeys((19, 34, 69, 75, 84, 90), 19))
ARMOR_TYPES = {fam: part for part, fams in (
    ("helmet", (16, 31, 66, 72, 81, 87)), ("upper", (17, 32, 67, 73, 82, 88)),
    ("lower", (18, 33, 68, 74, 83, 89)), ("hand", (20, 35, 70, 76, 85, 91)),
    ("foot", (21, 36, 71, 77, 86, 92))) for fam in fams}
#            raza, carpeta, prefijo, rol, trabajos, pais
BODIES = (("Human", "Human", "hu", "f", (0, 1), 0), ("Elf", "Elf", "el", "r", (2, 3), 1),
          ("Elf", "Elf", "el", "m", (4,), 1), ("Human", "Human", "hu", "m", (5,), 0),
          ("Deatheater", "DeathEater", "de", "f", (0, 1), 3), ("Vail", "Vile", "vi", "r", (2,), 4),
          ("Deatheater", "DeathEater", "de", "r", (3,), 3), ("Vail", "Vile", "vi", "m", (4, 5), 4))
ROLE = {"f": "Fighter", "r": "Rogue", "m": "Magic"}
CLASS_FIELDS = ("AttackFighter", "DefenseFighter", "PatrolRogue", "ShootRogue", "AttackMage", "DefenseMage")


def _bodies(item):
    t, country = item.get("ItemType", 0), item.get("Country", 6)
    if country in (0, 1, 3, 4):
        countries = (country,)
    elif country == 2:
        countries = (0, 1)
    elif country == 5:
        countries = (3, 4)
    elif t in (24, 39):
        countries = (0, 1) if t == 24 else (3, 4)
    else:
        countries = (0, 1, 3, 4)
    allowed = [b for b in BODIES if b[5] in countries]
    classes = [item.get(f, 0) for f in CLASS_FIELDS]
    return [b for b in allowed if any(classes[j] for j in b[4])] or allowed


def item_3d_targets(item, assets):
    """Item.SData (fila) -> [(etiqueta, ruta_de_tabla_en_el_sah, fila)]. Vacio si no tiene modelo 3D."""
    t, model = item.get("ItemType", 0), item.get("Model", 0)
    out = []
    if t in WEAPON_TYPES:
        p = assets.resolve("Item/%02d.ITM" % t) or assets.resolve("Item/%02d.ITM" % WEAPON_TYPES[t])
        if p:
            out.append(("Item\\%s" % p.rsplit("/", 1)[-1], p, model))
    elif t in ARMOR_TYPES:
        part = ARMOR_TYPES[t]
        for race, folder, prefix, role, _jobs, _c in _bodies(item):
            for gender, g in (("m", "M"), ("w", "F")):
                p = assets.resolve("Character/%s/%s%s%s_%s.MLT" % (folder, prefix, gender, role, part))
                if p:
                    out.append(("%s %s (%s)" % (race, ROLE[role], g), p, model))
    elif t == 42:
        seen = set()
        for race, folder, prefix, role, _j, _c in _bodies(item):
            if prefix in seen:
                continue
            seen.add(prefix)
            p = assets.resolve("Vehicle/Vehicle_%s_01.MON" % prefix.title())
            if p:
                out.append(("%s · %s" % (race, p.rsplit("/", 1)[-1]), p, model))
    elif t in (120, 121):
        kind = "Pet" if t == 120 else "Wing"
        p = assets.resolve("Character/%s/%s.MON" % (kind, kind)) or assets.find("%s.MON" % kind)
        if p:
            out.append((p.rsplit("/", 1)[-1], p, model))
    return out


def monster_3d_target(row, assets):
    p = assets.resolve("Monster/monster.MON") or assets.find("monster.MON", ("Monster",))
    return [("monster.MON", p, row.get("ModelId", 0))] if p else []


def npc_3d_target(row, assets):
    if "Model" not in row:
        return []
    p = assets.resolve("Npc/npc.MON") or assets.find("npc.MON", ("Npc",))
    return [("npc.MON", p, row.get("Model", 0))] if p else []

