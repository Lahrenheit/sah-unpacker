# -*- coding: utf-8 -*-
"""Descripciones de skills por nivel contra sus valores: "Increase attack by 24" en el nivel 1 tiene que coincidir
con el valor de ese nivel (WeaponValue 24). Se busca, para cada numero que cambia entre niveles, la columna que
mas veces coincide con el, y se marcan los niveles donde no coincide (como hace GX Studio al editar las
descripciones). Sin ventana: la usan gui/skillform.py y la revision de todo el Skill.SData."""
import re

NUM = re.compile(r"(?<![\w.])\d+(?![\w])")
# columnas de nivel que no son "el efecto" (no se buscan en la descripcion)
SKIP = frozenset({"SkillLevel", "RequiredLevel", "Point", "PrevSkill", "Icon", "Animation", "Effect", "Sound",
                  "Country", "Grow", "TypeShow", "TypeAttack", "TypeEffect", "TypeDetail", "TargetType", "StateType",
                  "AttackFighter", "DefenseFighter", "PatrolRogue", "ShootRogue", "AttackMage", "DefenseMage",
                  "Shield", "Weapon1", "Weapon2", "AttribType", "SuccessType", "DamageType", "TimeDamageType",
                  "ChangeType", "FixRange", "SkillId", "Id"} |
                 {"NeedWeapon%d" % i for i in range(1, 16)} |
                 {"AbilityType%d" % i for i in range(1, 11)})


def numbers(text):
    """[(inicio, fin, valor)] de los numeros enteros de un texto."""
    return [(m.start(), m.end(), int(m.group())) for m in NUM.finditer(text or "")]


def replace_number(text, k, value):
    """El texto con el numero k-esimo cambiado por value."""
    nums = numbers(text)
    if not 0 <= k < len(nums):
        return text
    a, b, _v = nums[k]
    return text[:a] + str(int(value)) + text[b:]


def _numeric(values):
    out = {}
    for f, v in values.items():
        if f in SKIP or isinstance(v, bool):
            continue
        try:
            out[f] = int(v)
        except (TypeError, ValueError):
            continue
    return out


def template(text):
    """El texto sin los numeros (para saber si dos niveles dicen lo mismo con otros valores)."""
    return " ".join(NUM.sub("#", text or "").split()).lower()


def analyze(descs, values):
    """descs = [texto por nivel], values = [{campo: valor} por nivel].
    Devuelve (mapa, problemas): mapa = {k: campo} para cada numero k de la descripcion que sigue a una columna;
    problemas = [(nivel, k, numero_en_texto, campo, valor)] donde no coinciden. Solo se comparan los niveles cuyo
    texto es el mismo que el de la mayoria (sin contar los numeros): si un nivel dice otra cosa no se marca."""
    n = len(descs)
    vals = [_numeric(v) for v in values]
    temps = [template(d) for d in descs]
    count = {}
    for tpl in temps:
        if tpl and "#" in tpl:
            count[tpl] = count.get(tpl, 0) + 1
    if not count:
        return {}, []
    main = max(count, key=count.get)
    same = [i for i in range(n) if temps[i] == main]
    if len(same) < 2:
        return {}, []
    nums = {i: [x[2] for x in numbers(descs[i])] for i in same}
    width = len(nums[same[0]])
    fields = set().union(*[set(vals[i]) for i in same])
    mapping, problems = {}, []
    for k in range(width):
        seq = {i: nums[i][k] for i in same}
        if len(set(seq.values())) < 2:                     # igual en todos los niveles: texto fijo
            continue
        best, hits = None, 0
        for f in sorted(fields):
            col = [vals[i].get(f) for i in same]
            if len(set(col)) < 2:                          # una columna que no cambia no explica un numero que si
                continue
            h = sum(1 for i in same if vals[i].get(f) == seq[i])
            if h > hits:
                best, hits = f, h
        if best is None or hits < 2 or hits < 0.6 * len(same):
            continue
        mapping[k] = best
        for i in same:
            if best in vals[i] and vals[i][best] != seq[i]:
                problems.append((i, k, seq[i], best, vals[i][best]))
    return mapping, problems


def fill_from(template, values, mapping):
    """Texto del nivel armado desde otro (por ejemplo el del nivel 1) con los valores de este nivel."""
    out = template
    for k in sorted(mapping, reverse=True):
        v = values.get(mapping[k])
        if v is not None:
            out = replace_number(out, k, v)
    return out


def scan(levels_by_skill):
    """levels_by_skill = {skill_id: (nombre, [texto], [{campo: valor}])} -> [(skill_id, nombre, problemas)]."""
    out = []
    for sid, (name, descs, values) in levels_by_skill.items():
        if len(descs) < 2:
            continue
        _m, probs = analyze(descs, values)
        if probs:
            out.append((sid, name, probs))
    return out
