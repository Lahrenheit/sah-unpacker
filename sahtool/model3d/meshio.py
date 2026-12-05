# -*- coding: utf-8 -*-
"""Mallas .3DO (objetos rigidos: armas, items) y .3DC (personajes y armaduras, con huesos) <-> OBJ.

Exportar: la malla tal cual esta en el archivo (sin la escala ni la rotacion que le aplican ITM / MLT), para
editarla en Blender y volver a importarla.
Importar: el OBJ reemplaza la malla de un .3DO / .3DC que ya existe:
  .3DO  se conserva el nombre de textura del original.
  .3DC  se conserva el esqueleto del original (version, huesos y matrices) y a cada vertice nuevo se le copian
        los huesos y pesos del vertice mas cercano del original (asi la armadura sigue moviendose con el cuerpo).
        Funciona bien si el modelo nuevo esta en la misma pose y lugar que el original (exportado de aca).
Ejes: Shaiya usa los de DirectX (mano izquierda): se invierte Z y el orden de los triangulos, y la V de la
textura, igual que en "Exportar OBJ" del visor.
"""
import struct

import numpy as np

from .core import STATIC_VERTEX, SKIN_VERTEX, SKIN_VERTEX_EP6, Cursor, I32, ModelFormatError

MAX_VERTS = 65535


def kind_of(name):
    n = name.lower()
    if n.endswith(".3do"):
        return "rigid"
    if n.endswith(".3dc"):
        return "skin"
    raise ModelFormatError("Solo .3DO y .3DC")


def parse(data, kind):
    """-> dict con head (bytes antes de los vertices), layout, vertices, faces, texture (3DO).
    Los .3DC de capas y alas sin huesos (cabecera 0) se leen solos como 'cloth'."""
    if kind == "rigid":
        return _parse(data, kind)
    try:
        return _parse(data, kind)
    except ModelFormatError:
        for alt in ("skin", "cloth", "cloth6", "rigid"):
            if alt == kind:
                continue
            try:
                return _parse(data, alt, True)
            except (ModelFormatError, ValueError, UnicodeDecodeError):
                pass
        raise


def _parse(data, kind, strict=False):
    cur = Cursor(data)
    tex = None
    if kind == "rigid":
        tex = cur.name()
        layout = STATIC_VERTEX
    elif kind in ("cloth", "cloth6"):
        if cur.unpack(I32)[0] != 0:
            raise ModelFormatError("Malla de capa con cabecera desconocida")
        layout = SKIN_VERTEX_EP6 if kind == "cloth6" else SKIN_VERTEX
    else:
        version = cur.unpack(I32)[0]
        layout = SKIN_VERTEX_EP6 if version == 444 else SKIN_VERTEX
        bones = cur.count(64)
        cur.take(bones * 64)
    head = data[:cur.position]
    n = cur.count(layout.itemsize)
    verts = np.frombuffer(cur.take(n * layout.itemsize), dtype=layout).copy()
    nf = cur.count(6)
    faces = np.frombuffer(cur.take(nf * 6), dtype="<u2").reshape(-1, 3).copy()
    tail = data[cur.position:]
    if (strict or kind.startswith("cloth")) and tail:
        raise ModelFormatError("Sobran %d bytes al final del modelo" % len(tail))
    return dict(head=head, layout=layout, vertices=verts, faces=faces, texture=tex, tail=tail)


def build(m):
    v, f = m["vertices"], m["faces"]
    return (m["head"] + struct.pack("<i", len(v)) + v.astype(m["layout"]).tobytes()
            + struct.pack("<i", len(f)) + f.astype("<u2").tobytes() + m.get("tail", b""))


def to_obj(data, kind, name="model", mtl=None):
    m = parse(data, kind)
    v = m["vertices"]
    out = ["# SAH Unpacker Tool - %s (malla sin transformar)" % name]
    if mtl:
        out += ["mtllib %s" % mtl, "usemtl %s" % name.rsplit(".", 1)[0]]
    out.append("o %s" % name.rsplit(".", 1)[0])
    out += ["v %.6f %.6f %.6f" % (x, y, -z) for x, y, z in v["position"]]
    out += ["vt %.6f %.6f" % (a, 1.0 - b) for a, b in v["uv"]]
    out += ["vn %.6f %.6f %.6f" % (x, y, -z) for x, y, z in v["normal"]]
    for a, b, c in m["faces"].astype(np.int64) + 1:
        out.append("f %d/%d/%d %d/%d/%d %d/%d/%d" % (a, a, a, c, c, c, b, b, b))
    return "\n".join(out) + "\n", m["texture"]


def read_obj(text):
    """-> (posiciones, uv, normales o None, caras) con vertices unicos por (v, vt, vn); triangula poligonos."""
    P, T, N = [], [], []
    key_index, pos, uv, nor, faces = {}, [], [], [], []
    for line in text.splitlines():
        s = line.split()
        if not s:
            continue
        if s[0] == "v" and len(s) >= 4:
            P.append([float(x) for x in s[1:4]])
        elif s[0] == "vt" and len(s) >= 3:
            T.append([float(s[1]), float(s[2])])
        elif s[0] == "vn" and len(s) >= 4:
            N.append([float(x) for x in s[1:4]])
        elif s[0] == "f" and len(s) >= 4:
            idx = []
            for tok in s[1:]:
                parts = (tok.split("/") + ["", ""])[:3]
                vi = int(parts[0])
                ti = int(parts[1]) if parts[1] else 0
                ni = int(parts[2]) if parts[2] else 0
                vi = vi - 1 if vi > 0 else len(P) + vi
                ti = (ti - 1 if ti > 0 else len(T) + ti) if ti else -1
                ni = (ni - 1 if ni > 0 else len(N) + ni) if ni else -1
                k = (vi, ti, ni)
                if k not in key_index:
                    key_index[k] = len(pos)
                    pos.append(P[vi])
                    uv.append(T[ti] if ti >= 0 else [0.0, 0.0])
                    nor.append(N[ni] if ni >= 0 else None)
                idx.append(key_index[k])
            for i in range(1, len(idx) - 1):
                faces.append((idx[0], idx[i], idx[i + 1]))
    if not pos or not faces:
        raise ModelFormatError("El OBJ no tiene caras")
    if len(P) == len(T) == len(N) and all(k[0] == k[1] == k[2] for k in key_index):
        # exportado de aca (v/vt/vn con el mismo numero): se conservan todos los vertices, tambien los sueltos
        order = {old: k[0] for k, old in key_index.items()}
        faces = [(order[a], order[b], order[c]) for a, b, c in faces]
        pos, uv, nor, key_index = list(P), list(T), list(N), {(i, i, i): i for i in range(len(P))}
    # orden estable: por indice de v / vt / vn (un OBJ exportado de aca vuelve con el mismo orden de vertices)
    keys = sorted(key_index, key=lambda k: k)
    remap = {key_index[k]: i for i, k in enumerate(keys)}
    pos = [pos[key_index[k]] for k in keys]
    uv = [uv[key_index[k]] for k in keys]
    nor = [nor[key_index[k]] for k in keys]
    faces = [(remap[a], remap[b], remap[c]) for a, b, c in faces]
    if len(pos) > MAX_VERTS:
        raise ModelFormatError("El OBJ tiene %d vertices (maximo %d)" % (len(pos), MAX_VERTS))
    pos = np.array(pos, dtype=np.float64)
    uv = np.array(uv, dtype=np.float64)
    faces = np.array(faces, dtype=np.int64)
    if any(n is None for n in nor):
        nrm = _normals(pos, faces)
        nor = np.array([n if n is not None else nrm[i] for i, n in enumerate(nor)], dtype=np.float64)
    else:
        nor = np.array(nor, dtype=np.float64)
    return pos, uv, nor, faces


def _normals(pos, faces):
    n = np.zeros_like(pos)
    a, b, c = pos[faces[:, 0]], pos[faces[:, 1]], pos[faces[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, faces[:, k], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    return n / np.where(ln == 0, 1, ln)


def _nearest(src, dst, chunk=2048):
    """Para cada punto de dst, el indice del punto mas cercano de src."""
    out = np.empty(len(dst), dtype=np.int64)
    s2 = (src ** 2).sum(1)
    for i in range(0, len(dst), chunk):
        d = dst[i:i + chunk]
        dist = s2[None, :] - 2 * d @ src.T + (d ** 2).sum(1)[:, None]
        out[i:i + chunk] = dist.argmin(1)
    return out


def from_obj(obj_text, template, kind):
    """Bytes del .3DO / .3DC nuevo (con el esqueleto / textura de template). Devuelve (bytes, info)."""
    m = parse(template, kind)
    pos, uv, nor, faces = read_obj(obj_text)
    pos = pos * np.array([1, 1, -1])                # de vuelta a los ejes de Shaiya
    nor = nor * np.array([1, 1, -1])
    faces = faces[:, [0, 2, 1]]
    lay = m["layout"]
    v = np.zeros(len(pos), dtype=lay)
    v["position"] = pos
    v["normal"] = nor
    v["uv"] = np.stack((uv[:, 0], 1.0 - uv[:, 1]), 1)
    info = {"verts": len(pos), "faces": len(faces), "old_verts": len(m["vertices"])}
    if kind == "skin":
        old = m["vertices"]
        near = _nearest(old["position"].astype(np.float64), pos)
        v["bones"] = old["bones"][near]
        if "weights" in lay.names:
            v["weights"] = old["weights"][near]
        else:
            v["weight"] = old["weight"][near]
        d = np.linalg.norm(old["position"][near].astype(np.float64) - pos, axis=1)
        ext = float(np.ptp(old["position"], axis=0).max()) or 1.0
        info["far"] = int((d > ext * 0.05).sum())     # vertices lejos de todo lo original (pesos dudosos)
    m["vertices"], m["faces"] = v, faces.astype(np.int64)
    return build(m), info
