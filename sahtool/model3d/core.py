# -*- coding: utf-8 -*-
"""Mallas, animaciones y render por software. Port de GX Studio (model_render.py y
equipment_models.py, BSD-3-Clause). Cambios: .3DC de EP6 (444) y camara con giro/inclinacion libres."""
import math
from dataclasses import dataclass
from struct import Struct

import numpy as np

I32 = Struct("<i")
ANI_HEADER = Struct("<IIH")
ROTATION_KEY = Struct("<I4f")
POSITION_KEY = Struct("<I3f")
STATIC_VERTEX = np.dtype([("position", "<f4", 3), ("normal", "<f4", 3), ("uv", "<f4", 2)])
SKIN_VERTEX = np.dtype([
    ("position", "<f4", 3), ("weight", "<f4"), ("bones", "u1", 4),
    ("normal", "<f4", 3), ("uv", "<f4", 2),
])
SKIN_VERTEX_EP6 = np.dtype([            # .3DC version 444: tres pesos (Parsec _3dcVertex)
    ("position", "<f4", 3), ("weights", "<f4", 3), ("bones", "u1", 4),
    ("normal", "<f4", 3), ("uv", "<f4", 2),
])
BACKGROUND = (238, 236, 231)
LIGHT = np.full(3, 1 / math.sqrt(3), dtype=np.float32)


class ModelFormatError(ValueError):
    pass


def decode_text(raw):
    text = raw.split(b"\0", 1)[0]
    try:
        return text.decode("utf-8")
    except UnicodeDecodeError:
        return text.decode("cp1252", errors="replace")


class Cursor:
    def __init__(self, data):
        self.data = data
        self.offset = 0

    @property
    def position(self):
        return self.offset

    def take(self, size):
        if size < 0 or size > len(self.data) - self.offset:
            raise ModelFormatError("Datos del modelo incompletos")
        start = self.offset
        self.offset += size
        return self.data[start:self.offset]

    def unpack(self, layout):
        return layout.unpack(self.take(layout.size))

    def word(self):
        return self.unpack(Struct("<I"))[0]

    def string(self):
        return self.take(self.word())

    def count(self, stride):
        value = self.unpack(I32)[0]
        if not 0 <= value <= (len(self.data) - self.offset) // max(1, stride):
            raise ModelFormatError("Cantidad invalida en la tabla del modelo")
        return value

    def name(self):
        return decode_text(self.take(self.count(1)))

    def names(self):
        return tuple(self.name() for _ in range(self.count(4)))

    def finish(self):
        if self.offset != len(self.data):
            raise ModelFormatError("Bytes de mas al final del archivo")


def basename(value):
    v = value.replace("\\", "/").rstrip("/")
    name = v.rsplit("/", 1)[-1]
    return name if name not in (".", "..") else ""


def dds_name(value):
    name = basename(value)
    if not name:
        return ""
    stem = name.rsplit(".", 1)[0] if "." in name else name
    return stem + ".dds"


@dataclass(frozen=True)
class Surface:
    mesh: str
    texture: str
    mesh_kind: str
    cutout: bool = False
    two_sided: bool = False
    pose: str = ""


@dataclass(frozen=True)
class ModelChoice:
    name: str
    surfaces: tuple
    glow: int = -1
    table: str = ""


# ------------------------------------------------------------------ mallas
@dataclass(frozen=True, eq=False)
class Mesh:
    vertices: np.ndarray
    faces: np.ndarray
    inverse_bind: object = None
    ep6: bool = False


def read_mesh(data, kind):
    """kind: 'rigid' (.3DO), 'skin' (.3DC), 'cloth' (.3DC sin huesos).
    Si el formato no coincide prueba las variantes que aparecen en clientes reales:
    .3DC sin huesos (capas, alas), con vertices de 3 pesos, o .3DO renombrado a .3DC."""
    try:
        return _read_mesh(data, kind)
    except ModelFormatError:
        if kind == "rigid":
            raise
        first = None
        for alt in ("skin", "cloth", "cloth6", "rigid"):
            if alt == kind:
                continue
            try:
                return _read_mesh(data, alt, True)
            except (ModelFormatError, ValueError, UnicodeDecodeError) as error:
                first = first or error
        raise


def _read_mesh(data, kind, strict=False):
    reader = Cursor(data)
    inverse = None
    ep6 = False
    if kind == "rigid":
        reader.name()
        layout = STATIC_VERTEX
    elif kind in ("cloth", "cloth6"):           # capas: Cloak\...\3DC y alas (sin huesos)
        if reader.unpack(I32)[0] != 0:
            raise ModelFormatError("Malla de capa con cabecera desconocida")
        ep6 = kind == "cloth6"
        layout = SKIN_VERTEX_EP6 if ep6 else SKIN_VERTEX
    else:
        version = reader.unpack(I32)[0]
        ep6 = version == 444
        layout = SKIN_VERTEX_EP6 if ep6 else SKIN_VERTEX
        bones = reader.count(64)
        inverse = np.frombuffer(reader.take(bones * 64), dtype="<f4").reshape(-1, 4, 4)
    vertex_count = reader.count(layout.itemsize)
    vertices = np.frombuffer(reader.take(vertex_count * layout.itemsize), dtype=layout)
    count = reader.count(6)
    faces = np.frombuffer(reader.take(count * 6), dtype="<u2").reshape(-1, 3)
    if (strict or kind.startswith("cloth")) and reader.position != len(data):
        raise ModelFormatError("Sobran %d bytes al final del modelo" % (len(data) - reader.position))
    faces = faces[(faces < vertex_count).all(axis=1)]
    if not len(vertices) or not len(faces):
        raise ModelFormatError("El modelo no tiene triangulos validos")
    return Mesh(vertices, faces, inverse, ep6)


def rotation_matrix(q):
    x, y, z, w = q
    return np.array((
        (1 - 2 * (y*y + z*z), 2 * (x*y + z*w), 2 * (x*z - y*w)),
        (2 * (x*y - z*w), 1 - 2 * (x*x + z*z), 2 * (y*z + x*w)),
        (2 * (x*z + y*w), 2 * (y*z - x*w), 1 - 2 * (x*x + y*y)),
    ), dtype=np.float32)


def sample(keys, frame, quaternion):
    if not keys:
        return None
    if frame <= keys[0][0]:
        return np.array(keys[0][1:], dtype=np.float32)
    for before, after in zip(keys, keys[1:]):
        if frame <= after[0]:
            left, right = (np.array(key[1:], dtype=np.float32) for key in (before, after))
            blend = (frame - before[0]) / max(1, after[0] - before[0])
            if quaternion:
                dot = float(left @ right)
                if dot < 0:
                    dot, right = -dot, -right
                if dot < 0.9995:
                    angle = math.acos(max(0, dot))
                    return (math.sin((1 - blend) * angle) * left + math.sin(blend * angle) * right) / math.sin(angle)
                mixed = left + (right - left) * blend
                return mixed / max(1e-8, float(np.linalg.norm(mixed)))
            return left + (right - left) * blend
    return np.array(keys[-1][1:], dtype=np.float32)


@dataclass(frozen=True, eq=False)
class AnimationClip:
    start: int
    end: int
    bones: tuple

    def pose(self, frame):
        result = []
        for parent, rest, rotations, positions in self.bones:
            local = rest.copy()
            rotation = sample(rotations, frame, True)
            position = sample(positions, frame, False)
            if rotation is not None:
                local[:3, :3] = rotation_matrix(rotation)
            if position is not None:
                local[3, :3] = position
            result.append(local @ result[parent] if 0 <= parent < len(result) else local)
        return np.asarray(result, dtype=np.float32).reshape(-1, 4, 4)


def read_animation(data):
    reader = Cursor(data)
    if data[:6] == b"ANI_V2":                     # EP6: firma y despues lo mismo
        reader.take(6)
    start, end, count = reader.unpack(ANI_HEADER)
    if count > 512:
        raise ModelFormatError("ANI con demasiados huesos")
    bones = []
    for _ in range(count):
        parent = reader.unpack(I32)[0]
        rest = np.frombuffer(reader.take(64), dtype="<f4").reshape(4, 4)
        rotations = [reader.unpack(ROTATION_KEY) for _ in range(reader.count(ROTATION_KEY.size))]
        positions = [reader.unpack(POSITION_KEY) for _ in range(reader.count(POSITION_KEY.size))]
        bones.append((parent, rest, rotations, positions))
    inverse = []
    for _, rest, _, _ in bones:
        try:
            with np.errstate(over="ignore", invalid="ignore"):
                matrix = np.linalg.inv(rest)
        except np.linalg.LinAlgError:
            matrix = None
        inverse.append(matrix if matrix is not None and np.isfinite(matrix).all() else np.eye(4, dtype=np.float32))
    local_bones = []
    for parent, rest, rotations, positions in bones:
        if 0 <= parent < count:
            with np.errstate(over="ignore", invalid="ignore"):
                local = rest @ inverse[parent]
            if np.isfinite(local).all():
                rest = local
        local_bones.append((parent, rest, rotations, positions))
    return AnimationClip(start, max(start, end), tuple(local_bones))


def skin_mesh(mesh, finals):
    positions = mesh.vertices["position"]
    normals = mesh.vertices["normal"]
    if mesh.inverse_bind is None or finals is None:
        return positions, normals
    count = min(len(mesh.inverse_bind), len(finals))
    if not count:
        return positions, normals
    palette = mesh.inverse_bind[:count] @ finals[:count]
    if mesh.ep6:
        bones = np.minimum(mesh.vertices["bones"][:, :3].astype(np.int32), count - 1)
        w = np.clip(mesh.vertices["weights"], 0, 1).astype(np.float32)
        total = w.sum(axis=1, keepdims=True)
        w = np.where(total > 1e-6, w / np.maximum(total, 1e-6), np.array((1, 0, 0), dtype=np.float32))
        transform = (palette[bones[:, 0]] * w[:, 0, None, None] + palette[bones[:, 1]] * w[:, 1, None, None]
                     + palette[bones[:, 2]] * w[:, 2, None, None])
    else:
        bones = np.minimum(mesh.vertices["bones"][:, :2].astype(np.int32), count - 1)
        weight = np.clip(mesh.vertices["weight"], 0, 1)[:, None]
        first, second = palette[bones[:, 0]], palette[bones[:, 1]]
        transform = first * weight[:, :, None] + second * (1 - weight[:, :, None])
    return (
        np.einsum("ni,nij->nj", positions, transform[:, :3, :3]) + transform[:, 3, :3],
        np.einsum("ni,nij->nj", normals, transform[:, :3, :3]),
    )


# ------------------------------------------------------------------ render
@dataclass(frozen=True, eq=False)
class PreparedSurface:
    spec: Surface
    positions: np.ndarray
    normals: object
    uv: np.ndarray
    faces: np.ndarray
    texture: np.ndarray
    uv2: object = None
    lightmap: object = None


@dataclass(frozen=True, eq=False)
class PreviewFrame:
    center: np.ndarray
    extent: np.ndarray
    distance: float
    focal: float


def sample_texture(texture, u, v, clamp=False):
    height, width = texture.shape[:2]
    x, y = u * width - .5, v * height - .5
    i, j = np.floor(x), np.floor(y)
    a, b = (x - i)[:, None], (y - j)[:, None]
    i, j = i.astype(np.int32), j.astype(np.int32)
    if clamp:
        left, right = np.clip(i, 0, width - 1), np.clip(i + 1, 0, width - 1)
        top, bottom = np.clip(j, 0, height - 1), np.clip(j + 1, 0, height - 1)
    else:
        left, right = i % width, (i + 1) % width
        top, bottom = j % height, (j + 1) % height
    return (
        ((1 - a) * texture[top, left] + a * texture[top, right]) * (1 - b)
        + ((1 - a) * texture[bottom, left] + a * texture[bottom, right]) * b
    )


BASE_YAW = {"weapon": 23, "shield": 35, "armor": 192, "cape": 192, "mount": 120, "npc": 180}
BASE_PITCH = {"shield": -58, "weapon": 13, "dungeon": 49, "water": 53}


def camera_axes(kind, turn, extent, tilt=0.0):
    yaw = BASE_YAW.get(kind, 30)
    if kind == "weapon" and extent[2] > extent[0] * 1.1:
        yaw = 75
    yaw = math.radians(yaw + turn)
    pitch = math.radians(max(-89.0, min(89.0, BASE_PITCH.get(kind, 9) + tilt)))
    outward = np.array((math.sin(yaw)*math.cos(pitch), math.sin(pitch), math.cos(yaw)*math.cos(pitch)))
    right = np.array((math.cos(yaw), 0, -math.sin(yaw)))
    up = np.cross(outward, right)
    if kind in ("mount", "npc"):
        right = -right                     # MON: vista nativa con caras en sentido horario
    if kind == "weapon":
        t = math.radians(14)
        right, up = right * math.cos(t) + up * math.sin(t), up * math.cos(t) - right * math.sin(t)
    return np.column_stack((right, up, outward)).astype(np.float32)


def fit_frame(positions, kind, width, height):
    positions = positions[np.isfinite(positions).all(axis=1)]
    if not len(positions):
        raise ModelFormatError("Geometria invalida")
    extent = np.ptp(positions, axis=0)
    axes = camera_axes(kind, 0, extent)
    reference = positions @ axes
    center = (reference.min(axis=0) + reference.max(axis=0)) * .5 @ axes.T
    focal = height / (2 * math.tan(math.radians(17)))
    size = np.array((width, height), dtype=np.float32)
    orbit = positions - center
    distance = float(np.linalg.norm(orbit, axis=1).max()) + .01
    for turn in range(0, 360, 30):
        offset = orbit @ camera_axes(kind, turn, extent)
        margin = .41 if kind == "weapon" else .43
        half_view = size * (margin if turn == 0 else .48)
        footprint = (np.abs(offset[:, :2]) / half_view).max(axis=1)
        distance = max(distance, float((offset[:, 2] + focal * footprint).max()))
    return PreviewFrame(center, extent, distance, focal)


def model_buffers(surfaces, frame, kind, width, height, axes, background=BACKGROUND):
    canvas = np.empty((height, width, 3), dtype=np.uint8)
    canvas[:] = background
    depth_buffer = np.zeros((height, width), dtype=np.float32)
    for surface in surfaces:
        points = (surface.positions - frame.center) @ axes
        depth = frame.distance - points[:, 2]
        ok = depth > 1e-3
        if not ok.all():
            surface = PreparedSurface(surface.spec, surface.positions, surface.normals, surface.uv,
                                      surface.faces[ok[surface.faces].all(axis=1)], surface.texture,
                                      surface.uv2, surface.lightmap)
            depth = np.maximum(depth, 1e-3)
        screen = points[:, :2] * (frame.focal / depth[:, None])
        screen[:, 0] += width * .5
        screen[:, 1] = height * .5 - screen[:, 1]
        untextured = surface.texture.shape[0] <= 2 and surface.texture.shape[1] <= 2
        if (kind in ("weapon", "shield", "world", "dungeon") or untextured) and surface.normals is not None \
                and np.isfinite(surface.normals).all() and np.abs(surface.normals).max() > 0:
            norms = surface.normals / np.maximum(1e-7, np.linalg.norm(surface.normals, axis=1)[:, None])
            diffuse = np.minimum(1, 128 / 255 + np.maximum(0, norms @ LIGHT))
        else:
            diffuse = np.ones(len(points), dtype=np.float32)
        if len(surface.faces):
            draw_triangles(canvas, depth_buffer, screen, 1 / depth, diffuse, surface)
    return canvas, depth_buffer


def draw_triangles(canvas, zbuffer, projected, reciprocal_depth, diffuse, surface, material=None):
    height, width = zbuffer.shape
    faces = surface.faces
    bounds = projected[faces]
    low = np.maximum(0, np.floor(bounds.min(axis=1))).astype(np.int64)
    high = np.minimum((width, height), np.ceil(bounds.max(axis=1))).astype(np.int64)
    spans = high - low
    a, b, c = bounds.transpose(1, 0, 2)
    ab, ac = b - a, c - a
    area = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    winding = np.abs(area) if surface.spec.two_sided else area
    visible = (winding >= 1e-6) & (spans > 0).all(axis=1)
    faces, a, ab, ac, area, low, spans = (values[visible] for values in (faces, a, ab, ac, area, low, spans))
    counts = spans[:, 0] * spans[:, 1]
    offsets = np.r_[0, np.cumsum(counts)]
    flat_depth, flat_pixels = zbuffer.ravel(), canvas.reshape(-1, 3)
    start = 0
    while start < len(faces):
        stop = max(start + 1, int(np.searchsorted(offsets, offsets[start] + 131_072, side="right")) - 1)
        region = slice(start, stop)
        ids = np.repeat(np.arange(start, stop), counts[region])
        positions = np.arange(offsets[start], offsets[stop]) - offsets[ids]
        x = low[ids, 0] + positions % spans[ids, 0]
        y = low[ids, 1] + positions // spans[ids, 0]
        px = y * width + x
        xx = x.astype(np.float32) + .5 - a[ids, 0]
        yy = y.astype(np.float32) + .5 - a[ids, 1]
        beta = (xx * ac[ids, 1] - yy * ac[ids, 0]) / area[ids]
        gamma = (ab[ids, 0] * yy - ab[ids, 1] * xx) / area[ids]
        alpha = 1 - beta - gamma
        start = stop
        inside = (alpha >= -1e-6) & (beta >= -1e-6) & (gamma >= -1e-6)
        if not inside.any():
            continue
        triangles, pixels = faces[ids[inside]], px[inside]
        weights = np.column_stack((alpha[inside], beta[inside], gamma[inside]))
        weights *= reciprocal_depth[triangles]
        depth = weights[:, 0] + weights[:, 1] + weights[:, 2]
        closer = depth > flat_depth[pixels]
        triangles, pixels, weights, depth = triangles[closer], pixels[closer], weights[closer], depth[closer]
        weights /= depth[:, None]
        texels = None
        if material is not None or surface.spec.cutout:
            uv = np.einsum("ij,ijk->ik", weights, surface.uv[triangles])
            texels = sample_texture(surface.texture, uv[:, 0], uv[:, 1],
                                    clamp=material is not None and material.clamp)
            keep = (texels[:, 3] > 127.5 if material is None else material.visible(texels))
            texels = texels[keep]
            triangles, pixels, weights, depth = triangles[keep], pixels[keep], weights[keep], depth[keep]
        if not len(pixels):
            continue
        order = np.lexsort((-depth, pixels))
        sorted_pixels = pixels[order]
        nearest = order[np.r_[True, sorted_pixels[1:] != sorted_pixels[:-1]]]
        triangles, pixels, weights = triangles[nearest], pixels[nearest], weights[nearest]
        if texels is None:
            uv = np.einsum("ij,ijk->ik", weights, surface.uv[triangles])
            texels = sample_texture(surface.texture, uv[:, 0], uv[:, 1])
        else:
            texels = texels[nearest]
        if material is not None:
            flat_pixels[pixels] = material.composite(texels, flat_pixels[pixels])
            continue
        lighting = np.einsum("ij,ij->i", weights, diffuse[triangles])
        colors = texels[:, :3] * lighting[:, None]
        if surface.lightmap is not None:
            uv2 = np.einsum("ij,ijk->ik", weights, surface.uv2[triangles])
            colors *= sample_texture(surface.lightmap, uv2[:, 0], uv2[:, 1], clamp=True)[:, :3] / 255
        flat_pixels[pixels] = np.clip(colors, 0, 255).astype(np.uint8)
        flat_depth[pixels] = depth[nearest]
