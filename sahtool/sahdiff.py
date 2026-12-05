# -*- coding: utf-8 -*-
"""Comparar dos data.sah (A = el de antes / el tuyo, B = el otro) y armar un parche que lleva A hasta B.

  added     estan en B y no en A
  removed   estan en A y no en B
  changed   estan en los dos con distinto contenido (primero por tamano; si es igual, por CRC32 del contenido)
"""
import os
import shutil
import tempfile
import zlib

from .archive import load_sah, path_str
from .i18n import tr
from .ops import extract_items
from .progress import Progress
from .util import raw_to_fs, human

BUF = 1 << 20


def _index(s):
    return {path_str(e.parent.parts() + (e.name,)).upper(): e for e in s.root.walk_files()}


def _crc(fh, e):
    fh.seek(e.offset)
    left, c = e.size, 0
    while left:
        b = fh.read(min(BUF, left))
        if not b:
            break
        c = zlib.crc32(b, c)
        left -= len(b)
    return c


def compare(a_path, b_path, content=True):
    """Devuelve dict(added, removed, changed, same) con rutas visibles (y los Sah abiertos en 'a' y 'b')."""
    a, b = load_sah(a_path), load_sah(b_path)
    ia, ib = _index(a), _index(b)
    added = sorted(k for k in ib if k not in ia)
    removed = sorted(k for k in ia if k not in ib)
    both = sorted(k for k in ia if k in ib)
    changed, same = [], 0
    check = [k for k in both if ia[k].size == ib[k].size] if content else []
    changed = [k for k in both if ia[k].size != ib[k].size]
    if check:
        pr = Progress(sum(ia[k].size for k in check) * 2, len(check))
        with open(a.saf, "rb") as fa, open(b.saf, "rb") as fb:
            for k in sorted(check, key=lambda k: ia[k].offset):
                if _crc(fa, ia[k]) != _crc(fb, ib[k]):
                    changed.append(k)
                pr.add(ia[k].size * 2, k)
                pr.file_done()
        pr.finish()
    changed.sort()
    same = len(both) - len(changed)
    disp_b = {k: path_str(e.parent.parts() + (e.name,)) for k, e in ib.items()}
    disp_a = {k: path_str(e.parent.parts() + (e.name,)) for k, e in ia.items()}
    return dict(a=a, b=b, ia=ia, ib=ib, added=[disp_b[k] for k in added], removed=[disp_a[k] for k in removed],
                changed=[disp_b[k] for k in changed], same=same, keys_added=added, keys_changed=changed)


def make_patch(res, out_patch, include_removed=True, only=None):
    """Parche con lo agregado y cambiado de B (y delete.lst con lo que B no tiene). only = rutas elegidas."""
    from .patch import create_patch
    keys = res["keys_added"] + res["keys_changed"]
    if only is not None:
        sel = {x.upper() for x in only}
        keys = [k for k in keys if k in sel]
    tmp = tempfile.mkdtemp(prefix="sahdiff_")
    try:
        items = []
        for k in keys:
            e = res["ib"][k]
            items.append(("f", e, "/".join(raw_to_fs(p) for p in e.parent.parts()[1:] + (e.name,))))
        stage = os.path.join(tmp, "data")
        if items:
            extract_items(res["b"], items, stage)
        dels = list(res["removed"]) if include_removed else []
        if only is not None:
            dels = [d for d in dels if d.upper() in sel]
        create_patch(out_patch, data_dir=stage if items else None, delete=dels or None)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return len(keys)


def report(res):
    print(tr("df_sum", len(res["added"]), len(res["changed"]), len(res["removed"]), res["same"]))
    for key, label in (("added", "+"), ("changed", "*"), ("removed", "-")):
        for p in res[key][:20]:
            print("  %s %s" % (label, p))
        if len(res[key]) > 20:
            print("  %s ... (%d)" % (label, len(res[key])))


def cmd_diff(a_path, b_path, out_patch=None, content=True):
    res = compare(a_path, b_path, content)
    report(res)
    if out_patch:
        n = make_patch(res, out_patch)
        print(tr("df_patch_ok", out_patch, n, human(os.path.getsize(out_patch))))
    return res
