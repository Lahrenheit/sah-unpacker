# -*- coding: utf-8 -*-
"""Arma las escenas del visor 3D a partir de archivos del data.sah y las dibuja.

SahAssets   busca archivos dentro del data.sah (sin importar mayusculas) y decodifica texturas.
open_asset  archivo del data.sah -> Document (tabla de filas + escena de cada fila).
Renderer    escena -> imagen RGB (numpy), con giro, inclinacion, zoom y tiempo (animaciones/efectos).

Las reglas de rutas (Monster\\3DC, Monster\\DDS, Item\\3DO, Character\\<Raza>\\<arquetipo>_<parte>.MLT ...)
y de materiales son las de GX Studio (BSD-3-Clause)."""
import threading
from dataclasses import dataclass, replace, field
from functools import lru_cache

import numpy as np

from .core import (BACKGROUND, ModelChoice, ModelFormatError, PreparedSurface, Surface, basename, camera_axes,
                   dds_name, decode_text, fit_frame, model_buffers, read_animation, read_mesh, skin_mesh, Cursor)
from .tables import MON_ANIMATIONS, ItmCatalog, MltCatalog, MonCatalog, name_at, slot_text
from .world import read_smod, read_vani
from .effects import IDENTITY, MAX_EMITTERS, Placement, compose, read_effect_mesh, read_eft
from .texture import decode_texture

MISSING = np.full((2, 2, 4), (176, 176, 182, 255), dtype=np.uint8)     # gris: textura que no esta
MAX_BYTES = 32 * 1024 * 1024


def _txt(b):
    return b.decode("cp1252", "replace")


class SahAssets:
    """Indice de un data.sah para buscar modelos y texturas por ruta o por nombre."""

    def __init__(self, sah):
        self.s = sah
        self.by_path = {}
        self.by_name = {}
        self.lock = threading.Lock()
        for e in sah.root.walk_files():
            parts = [_txt(p) for p in e.parent.parts()[1:]] + [_txt(e.name)]
            path = "/".join(parts)
            self.by_path[path.lower()] = (path, e)
            self.by_name.setdefault(parts[-1].lower(), []).append(path)

    def resolve(self, name):
        """Ruta como 'Monster/3DC/Mob_Ape_01.3DC' (o con \\) -> ruta real, o None."""
        if not name:
            return None
        hit = self.by_path.get(name.replace("\\", "/").strip("/").lower())
        return hit[0] if hit else None

    def find(self, base, prefer=()):
        """Busca por nombre de archivo en todo el data.sah; prefer = carpetas preferidas (en orden)."""
        cands = self.by_name.get(basename(base).lower(), [])
        if not cands:
            return None
        for p in prefer:
            p = p.lower().strip("/") + "/"
            for c in cands:
                if c.lower().startswith(p):
                    return c
        return cands[0]

    def entry(self, path):
        return self.by_path[path.lower()][1]

    def read(self, path):
        e = self.entry(path)
        if e.size > MAX_BYTES:
            raise ModelFormatError("%s pasa de 32 MB" % path)
        with self.lock, open(self.s.saf, "rb") as fh:
            fh.seek(e.offset)
            return fh.read(e.size)

    def texture_path(self, name, folders=(), search=True):
        """Textura de un modelo: primero en las carpetas indicadas, despues en todo el data.sah."""
        base = basename(name)
        if not base:
            return ""
        dds = dds_name(base)
        for folder in folders:
            for cand in dict.fromkeys((dds, base)):
                p = self.resolve(folder + "/" + cand)
                if p:
                    return p
        if search:
            for cand in dict.fromkeys((dds, base)):
                p = self.find(cand, ("entity/texture", "world/dungeon") + tuple(folders))
                if p:
                    return p
        return ""

    def folders_of(self, path):
        return path.replace("\\", "/").rsplit("/", 1)[0] if "/" in path else ""


# ------------------------------------------------------------------ escenas
@dataclass(frozen=True, eq=False)
class Layer:
    texture: str
    vertices: np.ndarray
    faces: np.ndarray
    cutout: bool = True


@dataclass(frozen=True, eq=False)
class Scene:
    kind: str = "armor"
    model: object = None           # ModelChoice
    layers: tuple = ()
    frame_ms: float = 0
    mesh_3de: object = None
    texture_3de: str = ""
    eft: tuple = ()                # (library, ((emisor, demora), ...))
    eft_file: str = ""
    bone_effects: tuple = ()       # ((hueso, emisor), ...) de Monster.EFT
    info: str = ""

    @property
    def animated(self):
        return bool(self.eft or (self.mesh_3de is not None and len(self.mesh_3de.keys) > 1)
                    or any(len(l.vertices) > 1 for l in self.layers)
                    or (self.model and any(s.pose for s in self.model.surfaces)))


@dataclass(eq=False)
class Document:
    columns: tuple                 # titulos de la tabla
    rows: list                     # [(valores...)]
    scenes: list                   # Scene o None (fila sin modelo)
    kind_label: str = ""
    animations: dict = field(default_factory=dict)   # fila -> [(nombre, ruta ANI)]


def _mon_doc(assets, path, raw):
    cat = MonCatalog(raw)
    folder = assets.folders_of(path)
    low = path.lower()
    kind = "mount" if "vehicle" in low else "npc"
    rows, scenes, anims = [], [], {}
    for i, rec in enumerate(cat.records):
        anim_list = []
        for slot, nm in zip(MON_ANIMATIONS, rec.animations):
            t = slot_text(nm)
            if t:
                p = assets.resolve("%s/ANI/%s" % (folder, basename(t))) or assets.find(basename(t), (folder,))
                if p:
                    anim_list.append((slot, p))
        pose = dict(anim_list).get("Breath") or (anim_list[0][1] if anim_list else "")
        surfaces, textures = [], set()
        for mesh_raw, tex_raw in rec.parts:
            mesh = basename(decode_text(mesh_raw))
            if not mesh:
                continue
            mp = assets.resolve("%s/3DC/%s" % (folder, mesh)) or assets.find(mesh, (folder,))
            tex = decode_text(tex_raw)
            tp = assets.texture_path(tex, (folder + "/DDS",)) if tex else ""
            textures.add(tex.lower())
            surfaces.append(Surface(mp or "%s/3DC/%s" % (folder, mesh), tp, "skin", True, False, pose))
        effects = ", ".join("%d→%d" % be for be in rec.bone_effects)
        rows.append((i, rec.display_name, len(rec.parts), len(textures), "%.4g" % rec.height,
                     len(rec.bone_effects), effects))
        scenes.append(Scene(kind, ModelChoice(rec.display_name or str(i), tuple(surfaces), table=path),
                            bone_effects=tuple(rec.bone_effects)) if surfaces else None)
        anims[i] = anim_list
    cols = ("#", "Name", "# Vert.", "# Text.", "Height", "# Eff.", "Effects")
    return Document(cols, rows, scenes, "%s · %d" % (cat.signature.decode(), len(rows)), anims)


ARMOR_POSE = lambda prefix: "ANI/%s_%s.ANI" % (prefix, "000_nomal" if prefix.startswith("vi") else "000_normal")  # noqa


def _table_doc(assets, path, raw, ext):
    folder = assets.folders_of(path)
    if ext in (".itm", ".it2"):
        cat = ItmCatalog(raw)
        kind = "weapon"
        pose = ""
    else:
        cat = MltCatalog(raw)
        kind = "armor"
        prefix = basename(path).split("_", 1)[0].lower()
        pose = assets.resolve("%s/%s" % (folder, ARMOR_POSE(prefix))) or ""
    rows, scenes = [], []
    for i, r in enumerate(cat.records):
        mesh = basename(name_at(cat.meshes, r.mesh))
        tex = basename(name_at(cat.textures, r.texture))
        if kind == "weapon":
            mp = assets.resolve("%s/3DO/%s" % (folder, mesh)) if mesh else None
            tp = assets.texture_path(tex, (folder + "/DDS",)) if tex else ""
            surf = Surface(mp or mesh, tp, "rigid", r.alpha == 0)
        else:
            mp = assets.resolve("%s/3DC/%s" % (folder, mesh)) if mesh else None
            tp = assets.texture_path(tex, (folder + "/DDS",)) if tex else ""
            surf = Surface(mp or mesh, tp, "skin", r.alpha == 0, True, pose)
        rows.append((i, mesh or "-", tex or "-", r.glow if kind == "weapon" else r.alpha))
        scenes.append(Scene(kind, ModelChoice(mesh, (surf,), r.glow, path)) if mesh and mp else None)
    cols = ("#", "Mesh", "Texture", "Glow" if kind == "weapon" else "Alpha")
    return Document(cols, rows, scenes, "%s · %d" % (cat.signature.decode(), len(rows)))


def _mesh_refs(assets, mesh_path):
    """Texturas con las que se usa una malla, segun los MON/MLT/ITM de su carpeta."""
    name = basename(mesh_path).lower()
    folder = assets.folders_of(assets.folders_of(mesh_path))      # Monster/3DC/x -> Monster
    out = {}
    prefix = folder.lower() + "/"
    for low, (p, _e) in list(assets.by_path.items()):
        if not low.startswith(prefix) or "/" in low[len(prefix):]:
            continue
        ext = low.rsplit(".", 1)[-1]
        if ext not in ("mon", "mlt", "itm", "it2"):
            continue
        try:
            raw = assets.read(p)
            if ext == "mon":
                for rec in MonCatalog(raw).records:
                    for m, t in rec.parts:
                        if basename(decode_text(m)).lower() == name:
                            out.setdefault(basename(decode_text(t)), "")
            else:
                cat = (MltCatalog if ext == "mlt" else ItmCatalog)(raw)
                pose = ""
                if ext == "mlt":
                    pose = assets.resolve("%s/%s" % (folder, ARMOR_POSE(basename(p).split("_", 1)[0].lower()))) or ""
                for r in cat.records:
                    if basename(name_at(cat.meshes, r.mesh)).lower() == name:
                        out.setdefault(basename(name_at(cat.textures, r.texture)), pose)
        except (ValueError, OSError):
            continue
    return folder, out


def _mesh_doc(assets, path, raw, ext):
    kind_mesh = "rigid" if ext == ".3do" else "skin"
    mesh = read_mesh(raw, kind_mesh)
    low = path.lower()
    if ext == ".3do":
        kind = "weapon"
    elif low.startswith(("monster/", "npc/", "vehicle/")):
        kind = "mount" if low.startswith("vehicle/") else "npc"
    else:
        kind = "armor"
    folder, refs = _mesh_refs(assets, path)
    if ext == ".3do":
        head = Cursor(raw).name()
        if head:
            refs.setdefault(basename(head), "")
    if not refs:
        stem = basename(path).rsplit(".", 1)[0]
        refs[stem + ".dds"] = ""
    detail = "%d vertices · %d triangles%s" % (len(mesh.vertices), len(mesh.faces), " · EP6" if mesh.ep6 else "")
    rows, scenes, seen = [], [], set()
    for tex, pose in refs.items():
        tp = assets.texture_path(tex, (folder + "/DDS", assets.folders_of(path)))
        if tp in seen:
            continue
        seen.add(tp)
        surf = Surface(path, tp, kind_mesh, True, True, pose)
        rows.append((len(rows), basename(tp) if tp else tex + " (no esta)", "Si" if pose else "-"))
        scenes.append(Scene(kind, ModelChoice(basename(path), (surf,)), info=detail))
    return Document(("#", "Texture", "Pose"), rows, scenes, detail)


def _world_doc(assets, path, raw, ext):
    if ext == ".smod":
        parts, interval = read_smod(raw), 0
    else:
        parts, interval = read_vani(raw)
    layers = []
    rows = []
    for i, part in enumerate(parts):
        if not part.vertices.shape[1] or not len(part.faces):
            continue
        tp = assets.texture_path(part.texture, ("Entity/Texture",))
        layers.append(Layer(tp, part.vertices, part.faces))
        rows.append((i, part.texture or "-", part.vertices.shape[1], len(part.faces)))
    nv = sum(l.vertices.shape[1] for l in layers)
    nt = sum(len(l.faces) for l in layers)
    info = "%d vertices · %d triangles" % (nv, nt)
    scene = Scene("world", layers=tuple(layers), frame_ms=interval, info=info)
    return Document(("#", "Texture", "Vertices", "Triangles"), [("*", "(todo el modelo)", nv, nt)] + rows,
                    [scene] + [replace(scene, layers=(l,)) for l in layers], info)


def _3de_doc(assets, path, raw):
    mesh = read_effect_mesh(raw)
    name = Cursor(raw).name()
    tp = assets.texture_path(name, ("Effect/DDS",)) if name else ""
    info = "%d vertices · %d triangles · %d keyframes" % (len(mesh.vertices), len(mesh.faces), len(mesh.keys))
    return Document(("#", "Texture"), [(0, basename(tp) if tp else (name or "-"))],
                    [Scene("npc", mesh_3de=mesh, texture_3de=tp, info=info)], info)


def _eft_doc(assets, path, raw):
    lib = read_eft(raw)
    rows, scenes = [], []
    for i, (nm, recs) in enumerate(zip(lib.sequence_names, lib.sequences)):
        if recs:
            rows.append(("S%d" % i, nm or "Sequence %d" % i, len(recs)))
            scenes.append(Scene("npc", eft=(lib, tuple(recs)), eft_file=path, info="%d emitter instances" % len(recs)))
    for i, e in enumerate(lib.emitters):
        rows.append(("E%d" % i, e.name or "Emitter %d" % i, 1))
        scenes.append(Scene("npc", eft=(lib, ((i, 0.0),)), eft_file=path, info="Emitter %d" % i))
    return Document(("#", "Name", "Emitters"), rows, scenes,
                    "%d sequences · %d emitters" % (len(lib.sequences), len(lib.emitters)))


def open_asset(assets, path):
    raw = assets.read(path)
    ext = "." + path.rsplit(".", 1)[-1].lower()
    if ext == ".mon":
        return _mon_doc(assets, path, raw)
    if ext in (".itm", ".it2", ".mlt"):
        return _table_doc(assets, path, raw, ext)
    if ext in (".3dc", ".3do"):
        return _mesh_doc(assets, path, raw, ext)
    if ext in (".smod", ".vani"):
        return _world_doc(assets, path, raw, ext)
    if ext == ".3de":
        return _3de_doc(assets, path, raw)
    if ext == ".eft":
        return _eft_doc(assets, path, raw)
    raise ModelFormatError("Formato sin visor 3D: " + ext)


# ------------------------------------------------------------------ render
class Renderer:
    def __init__(self, assets):
        self.assets = assets

    @lru_cache(maxsize=64)
    def texture(self, path):
        if not path:
            return MISSING
        try:
            return decode_texture(path, self.assets.read(path))
        except (ValueError, KeyError, OSError, IndexError):
            return MISSING

    @lru_cache(maxsize=16)
    def clip(self, path):
        return read_animation(self.assets.read(path))

    @lru_cache(maxsize=64)
    def mesh(self, path, kind):
        return read_mesh(self.assets.read(path), kind)

    def bones(self, pose_path, frame=None):
        if not pose_path:
            return None
        try:
            c = self.clip(pose_path)
        except (ModelFormatError, KeyError, OSError, ValueError):
            return None
        return c.pose(c.start if frame is None else frame)

    def prepare(self, surface, anim=None, t=0.0):
        """anim: ruta de un .ANI para animar (None = pose de reposo del modelo)."""
        mesh = self.mesh(surface.mesh, surface.mesh_kind)
        pose = anim or surface.pose
        frame = None
        if anim:
            c = self.clip(anim)
            frame = c.start + (t * 30) % max(1, c.end - c.start + 1)
        finals = self.bones(pose, frame)
        positions, normals = skin_mesh(mesh, finals)
        uv = mesh.vertices["uv"]
        if not np.isfinite(positions).all():
            positions = np.where(np.isfinite(positions), positions, 0)
        return PreparedSurface(surface, positions, normals, uv, mesh.faces, self.texture(surface.texture))

    def surfaces(self, scene, anim=None, t=0.0):
        if scene.model is not None:
            out = []
            for s in scene.model.surfaces:
                try:
                    out.append(self.prepare(s, anim, t))
                except KeyError:
                    continue
            if not out:
                raise ModelFormatError("Las mallas del modelo no estan en el data.sah")
            return tuple(out)
        if scene.mesh_3de is not None:
            pts, uv = scene.mesh_3de.sample(t, True)
            return (PreparedSurface(Surface("", "", "rigid", True, True), pts, np.zeros_like(pts), uv,
                                    scene.mesh_3de.faces, self.texture(scene.texture_3de)),)
        out = []
        for l in scene.layers:
            idx = int(t * 1000 / scene.frame_ms) % len(l.vertices) if scene.frame_ms and len(l.vertices) > 1 else 0
            data = l.vertices[idx]
            faces = l.faces[(l.faces < len(data)).all(axis=1)]
            pos, nor, uv = data["position"], data["normal"], data["uv"]
            ok = np.isfinite(pos).all(axis=1) & np.isfinite(uv).all(axis=1)
            if not ok.all():
                faces = faces[ok[faces].all(axis=1)]
                pos = np.where(ok[:, None], pos, 0)
            out.append(PreparedSurface(Surface("", "", "rigid", l.cutout, True), pos,
                                       np.where(np.isfinite(nor), nor, 0), uv, faces, self.texture(l.texture)))
        return tuple(out)

    def frame(self, scene, width, height):
        key = (id(scene), width, height)
        cache = self.__dict__.setdefault("_frames", {})
        if key in cache and cache[key][0] is not scene:        # id reutilizado por otra escena
            del cache[key]
        if key not in cache:
            if scene.eft:
                cache[key] = (scene, self.effect_frame(scene, width, height))
            elif scene.mesh_3de is not None:
                m = scene.mesh_3de
                cache[key] = (scene, fit_frame(np.concatenate([m.vertices] + [f[:, :3] for f in m.frames]),
                                               scene.kind, width, height))
            else:
                pts = np.concatenate([s.positions for s in self.surfaces(scene)])
                cache[key] = (scene, fit_frame(pts, scene.kind, width, height))
            if len(cache) > 64:
                cache.pop(next(iter(cache)))
        return cache[key][1]

    # -------------------------------------------------- efectos
    def placement(self, library, index, matrix, delay):
        if not 0 <= index < len(library.emitters):
            raise ModelFormatError("Emisor %d fuera de rango" % index)
        e = library.emitters[index]
        if not (0 <= e.source <= 12 and 0 <= e.destination <= 12):
            raise ModelFormatError("Emisor %d con mezcla no soportada" % index)
        names = [self.assets.texture_path(library.textures[i], ("Effect/DDS",), search=True)
                 for i in e.textures if 0 <= i < len(library.textures)]
        names = [n for n in names if n]
        if not names:
            raise ModelFormatError("Emisor %d sin texturas en el data.sah" % index)
        mesh = path = None
        if 0 <= e.mesh_index < len(library.meshes):
            mp = self.assets.resolve("Effect/3DE/" + basename(library.meshes[e.mesh_index])) or \
                self.assets.find(basename(library.meshes[e.mesh_index]), ("Effect/3DE",))
            if mp:
                m = self.effect_mesh(mp)
                if e.billboard:
                    path = m
                else:
                    mesh = m
            elif not e.billboard:
                raise ModelFormatError("Emisor %d: falta la malla %s" % (index, library.meshes[e.mesh_index]))
        return Placement(e, tuple(self.texture(n) for n in names), mesh, path, matrix, delay)

    @lru_cache(maxsize=32)
    def effect_mesh(self, path):
        return read_effect_mesh(self.assets.read(path))

    @lru_cache(maxsize=8)
    def library(self, path):
        return read_eft(self.assets.read(path))

    def placements(self, scene):
        cache = self.__dict__.setdefault("_plc", {})
        hit = cache.get(id(scene))
        if hit and hit[0] is scene:
            return hit[1]
        out, issues = [], []
        if scene.eft:
            library, records = scene.eft
            tmpl = {}
            for index, delay in records:
                if index not in tmpl:
                    try:
                        tmpl[index] = self.placement(library, index, IDENTITY, 0)
                    except (OSError, ValueError, KeyError) as err:
                        issues.append("Emisor %d: %s" % (index, err))
                        tmpl[index] = None
                if tmpl[index] is not None:
                    out.append(replace(tmpl[index], delay=max(0, delay)))
        res = (tuple(out), tuple(dict.fromkeys(issues)))
        cache[id(scene)] = (scene, res)
        if len(cache) > 64:
            cache.pop(next(iter(cache)))
        return res

    def effect_frame(self, scene, width, height):
        radius = 1.0
        for p in self.placements(scene)[0]:
            e = p.emitter
            size = float(np.abs(e.sizes[:, :2]).max()) if len(e.sizes) else .3
            travel = np.linalg.norm(e.vectors[0]) + np.linalg.norm(e.vectors[2])
            travel += float(np.abs(e.vectors[3:]).max()) * e.life
            mesh_scale = float(np.abs(p.mesh.vertices).max()) if p.mesh is not None else 1
            radius = max(radius, float(travel) + size * mesh_scale)
        radius = min(5000, radius)
        pts = np.array(((0, 0, -radius), (0, 0, radius), (radius, 0, 0), (-radius, 0, 0),
                        (0, radius, 0), (0, -radius, 0)), dtype=np.float32)
        return fit_frame(pts, "npc", width, height)

    def bone_placements(self, scene, bones):
        """Efectos pegados a los huesos de un monstruo (columna Effects del MON, Effect\\Monster.EFT)."""
        out, issues = [], []
        eff = self.assets.resolve("Effect/Monster.EFT") or self.assets.resolve("Monster/Monster.EFT")
        if not eff:
            return out, ["Falta Effect\\Monster.EFT"]
        try:
            lib = self.library(eff)
        except (ValueError, KeyError, OSError) as err:
            return out, [str(err)]
        for bone, eid in scene.bone_effects:
            if bone < 0 or eid < 0:
                continue
            if bones is None or bone >= len(bones):
                issues.append("Hueso %d fuera de rango" % bone)
                continue
            if len(out) >= MAX_EMITTERS:
                break
            try:
                out.append(self.placement(lib, eid, bones[bone], 0))
            except (OSError, ValueError, KeyError) as err:
                issues.append(str(err))
        return out, issues

    # -------------------------------------------------- dibujar
    def render(self, scene, width, height, turn=0.0, tilt=0.0, zoom=1.0, t=0.0, anim=None, effects=True):
        """Devuelve (imagen RGB uint8 (alto, ancho, 3), avisos)."""
        frame = self.frame(scene, width, height)
        frame = replace(frame, focal=frame.focal * zoom)
        axes = camera_axes(scene.kind, turn, frame.extent, tilt)
        if scene.eft:
            placements, issues = self.placements(scene)
            canvas = np.full((height, width, 3), (85, 85, 88), dtype=np.uint8)
            depth = np.zeros((height, width), dtype=np.float32)
            if placements:
                cycle = max(p.delay + p.emitter.duration + (p.emitter.life or 1) for p in placements)
                if any(not p.emitter.loop for p in placements):
                    t %= max(1.5, cycle + .3)
            img = compose(canvas, depth, [p.particles(t, axes, frame) for p in placements], include_each=True)
            return img, issues
        surfaces = self.surfaces(scene, anim, t)
        fx = []
        issues = []
        bg = BACKGROUND
        if effects and scene.bone_effects and scene.model is not None:
            s0 = scene.model.surfaces[0]
            bones = None
            pose = anim or s0.pose
            if pose:
                c = self.clip(pose)
                bones = c.pose(c.start + (t * 30) % max(1, c.end - c.start + 1) if anim else c.start)
            else:
                try:
                    inv = self.mesh(s0.mesh, s0.mesh_kind).inverse_bind
                    bones = np.linalg.pinv(inv) if inv is not None and len(inv) else None
                except (KeyError, ValueError, np.linalg.LinAlgError):
                    bones = None
            fx, issues = self.bone_placements(scene, bones)
            if fx:
                bg = (108, 108, 110)
        canvas, depth = model_buffers(surfaces, frame, scene.kind, width, height, axes, background=bg)
        if fx:
            canvas = compose(canvas, depth, [p.particles(t, axes, frame) for p in fx])
        return canvas, issues


ANIM_SLOTS = MON_ANIMATIONS
