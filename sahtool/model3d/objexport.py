# -*- coding: utf-8 -*-
"""Exportar lo que muestra el visor 3D a .OBJ + .MTL + texturas .png (para abrirlo en Blender u otro programa).

Se exporta la pose del momento (si hay animacion, el cuadro que se ve). Shaiya usa ejes de DirectX (mano
izquierda): se invierte Z y el orden de los triangulos, y la V de las texturas (OBJ la cuenta desde abajo).
"""
import os
import re

import numpy as np


def _safe(name, used):
    base = re.sub(r"[^A-Za-z0-9_.-]+", "_", name or "mat").strip("_") or "mat"
    n, k = base, 2
    while n.lower() in used:
        n = "%s_%d" % (base, k)
        k += 1
    used.add(n.lower())
    return n


def export_obj(surfaces, path, name="model"):
    """surfaces: PreparedSurface (positions, normals, uv, faces, texture RGBA). Devuelve (vertices, caras)."""
    from ..texconv import write_png
    folder = os.path.dirname(os.path.abspath(path))
    stem = os.path.splitext(os.path.basename(path))[0]
    mtl = stem + ".mtl"
    used, tex_names = set(), {}
    obj = ["# SAH Unpacker Tool - %s" % name, "mtllib %s" % mtl]
    mats = []
    base = 1
    nv = nf = 0
    for i, s in enumerate(surfaces):
        pos = np.asarray(s.positions, dtype=np.float64)
        uv = np.asarray(s.uv, dtype=np.float64)
        nor = np.asarray(s.normals, dtype=np.float64) if s.normals is not None else np.zeros_like(pos)
        faces = np.asarray(s.faces, dtype=np.int64)
        if not len(pos) or not len(faces):
            continue
        tname = os.path.basename((s.spec.texture or "").replace("\\", "/")) or "surface%d" % i
        key = (id(s.texture), tname.lower())
        if key not in tex_names:
            mat = _safe(os.path.splitext(tname)[0], used)
            png = mat + ".png"
            with open(os.path.join(folder, png), "wb") as fh:
                fh.write(write_png(np.ascontiguousarray(s.texture)))
            tex_names[key] = mat
            mats += ["newmtl %s" % mat, "Ka 1 1 1", "Kd 1 1 1", "Ks 0 0 0", "d 1", "illum 1", "map_Kd %s" % png]
            if s.spec.cutout:
                mats.append("map_d %s" % png)
            mats.append("")
        mat = tex_names[key]
        obj.append("o %s_%d" % (mat, i))
        obj.append("usemtl %s" % mat)
        obj.extend("v %.6f %.6f %.6f" % (x, y, -z) for x, y, z in pos)
        obj.extend("vt %.6f %.6f" % (u, 1.0 - v) for u, v in uv[:, :2])
        obj.extend("vn %.6f %.6f %.6f" % (x, y, -z) for x, y, z in nor)
        for a, b, c in faces + base:
            obj.append("f %d/%d/%d %d/%d/%d %d/%d/%d" % (a, a, a, c, c, c, b, b, b))
        base += len(pos)
        nv += len(pos)
        nf += len(faces)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(obj) + "\n")
    with open(os.path.join(folder, mtl), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(mats))
    return nv, nf
