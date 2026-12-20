# -*- coding: utf-8 -*-
"""Efectos de las skills (como la pestana "Skill Effects" de effect-renderer, github.com/cupsocino/effect-renderer):
para cada skill, que .EFT y que secuencia usa en cada momento (inicio del casteo, casteo, proyectil,
secundario, area, impacto) segun el nivel.

El juego guarda esa relacion dentro de game.exe, asi que se lee de un catalogo JSON con el formato de
effect-renderer (src/skill_effect_catalogue.json): {"classes": [...], "roles": [{key, label}], "skills": [
  {id, name, classes, roles: {startCast: {effect, sequenceExpression, requestedSequenceIds, sequenceNames}, ...}}]}.
Viene incluido (sahtool/model3d/data/skill_effect_catalogue.json, de effect-renderer de cupsocino). Con
"Elegir catalogo..." se puede usar otro (p.ej. uno actualizado) y queda recordado."""
import json
import os

from .core import basename
from .effects import read_eft
from .scenes import Document, Scene
from ..errlog import cfg_path as _cfg_path

CFG = _cfg_path(".sah_tool_skilleffects.json")
CATALOG_NAME = "skill_effect_catalogue.json"
ROLE_ORDER = ("startCast", "casting", "castProjectile", "secondaryOrStop", "area", "target")


def find_catalog(extra_dirs=()):
    """Catalogo recordado, o skill_effect_catalogue.json junto al programa / en las carpetas indicadas."""
    try:
        with open(CFG, encoding="utf-8") as fh:
            p = json.load(fh).get("catalog", "")
        if p and os.path.isfile(p):
            return p
    except (OSError, ValueError):
        pass
    import sys
    dirs = list(extra_dirs) + [os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False)
                                                              else sys.argv[0] or ".")), os.getcwd()]
    for d in dirs:
        for sub in ("", "src"):
            p = os.path.join(d, sub, CATALOG_NAME)
            if os.path.isfile(p):
                return p
    return bundled_catalog()


def bundled_catalog():
    """El catalogo que viene con el programa (tambien dentro del .exe de PyInstaller)."""
    import sys
    for base in (os.path.dirname(os.path.abspath(__file__)),
                 os.path.join(getattr(sys, "_MEIPASS", ""), "sahtool", "model3d")):
        p = os.path.join(base, "data", CATALOG_NAME)
        if os.path.isfile(p):
            return p
    return None


def remember_catalog(path):
    try:
        with open(CFG, "w", encoding="utf-8") as fh:
            json.dump({"catalog": path}, fh)
    except OSError:
        pass


class Catalog:
    def __init__(self, path):
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        if not isinstance(d, dict) or "skills" not in d:
            raise ValueError("No es un catalogo de efectos de skills (falta \"skills\").")
        self.path = path
        self.classes = list(d.get("classes") or [])
        self.role_labels = {r["key"]: r.get("label", r["key"]) for r in d.get("roles", []) if "key" in r}
        self.skills = [s for s in d["skills"] if isinstance(s, dict) and "id" in s]
        self.by_id = {int(s["id"]): s for s in self.skills}

    def roles(self, skill):
        """[(clave, rol)] con efecto, en el orden del juego."""
        rs = skill.get("roles") or {}
        keys = [k for k in ROLE_ORDER if k in rs] + [k for k in rs if k not in ROLE_ORDER]
        return [(k, rs[k]) for k in keys if (rs[k] or {}).get("effect")]

    def has_effects(self, skill):
        return bool(self.roles(skill))


def _mappings(text):
    """'0:nombre; 1:<clamps to 0:nombre>' -> {pedido: (efectivo, nombre)}."""
    import re
    out = {}
    for part in (text or "").split(";"):
        part = part.strip()
        if ":" not in part:
            continue
        a, name = part.split(":", 1)
        try:
            req = int(a)
        except ValueError:
            continue
        m = re.match(r"^<clamps to\s+(\d+):(.*)>$", name)
        out[req] = (int(m.group(1)), m.group(2)) if m else (req, name)
    return out


def sequence_for(role, level):
    """Secuencia del .EFT para un nivel de la skill (1..). 'level - 1' depende del nivel; si no, es fija."""
    expr = (role.get("sequenceExpression") or "").replace(" ", "")
    ids = role.get("requestedSequenceIds") or []
    if expr == "level-1":
        req = max(0, level - 1)
        if ids:
            req = min(req, max(ids))
    else:
        try:
            req = int(expr)
        except ValueError:
            req = ids[0] if ids else 0
    eff, name = _mappings(role.get("sequenceNames")).get(req, (req, ""))
    return eff, name


def effect_path(assets, effect):
    """'data/Effect/IN_ma_earth.EFT' -> ruta real en el data.sah / disco (o None)."""
    p = effect.replace("\\", "/")
    if p.lower().startswith("data/"):
        p = p[5:]
    return assets.resolve(p) or assets.find(basename(p), ("Effect",))


def build_document(assets, catalog, skill, level, role_label=lambda k, d: d):
    """Documento del visor: una fila por momento de la skill (con su .EFT y secuencia del nivel)."""
    rows, scenes = [], []
    libs = {}
    for key, role in catalog.roles(skill):
        path = effect_path(assets, role["effect"])
        seq, sname = sequence_for(role, level)
        label = role_label(key, role.get("label") or catalog.role_labels.get(key, key))
        if not path:
            rows.append((label, basename(role["effect"]) + " (no esta)", "-"))
            scenes.append(None)
            continue
        if path not in libs:
            try:
                libs[path] = read_eft(assets.read(path))
            except Exception:  # noqa
                libs[path] = None
        lib = libs[path]
        if lib is None or not lib.sequences:
            rows.append((label, basename(path) + " (no se pudo leer)", "-"))
            scenes.append(None)
            continue
        seq = min(max(0, seq), len(lib.sequences) - 1)
        recs = lib.sequences[seq]
        nm = sname or (lib.sequence_names[seq] if seq < len(lib.sequence_names) else "")
        rows.append((label, basename(path), "%d%s" % (seq, " · " + nm if nm else "")))
        scenes.append(Scene("npc", eft=(lib, tuple(recs)), eft_file=path,
                            info="%s · %s · secuencia %d · %d emisores" % (label, basename(path), seq, len(recs)))
                      if recs else None)
    name = skill.get("name") or str(skill.get("id"))
    return Document(("Momento", "EFT", "Secuencia"), rows, scenes,
                    "%s (Id %s) · nivel %d" % (name, skill.get("id"), level))
