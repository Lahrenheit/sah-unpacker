# -*- coding: utf-8 -*-
"""Comparar el mismo .SData del cliente y del servidor (como el "Rules in sync" de GX Studio).

Se comparan los datos ya descifrados, fila por fila (por posicion en cada tabla), incluidas las listas variables
(items de un mercader, quests de un NPC...). Los textos se comparan por sus bytes exactos.
Copiar de un lado al otro mantiene siempre el cifrado del archivo de destino.
"""
from .schema import Text, deepcopy
from .formats import SDataDoc

SAME, DIFF, ONLY_A, ONLY_B = "same", "diff", "only_a", "only_b"


def _fmt(v):
    if isinstance(v, Text):
        t = v.text
        return repr(t if len(t) <= 60 else t[:57] + "...")
    if isinstance(v, float):
        return ("%.4f" % v).rstrip("0").rstrip(".")
    if isinstance(v, dict):
        t = ", ".join("%s=%s" % (k, _fmt(x)) for k, x in v.items() if not isinstance(x, (list, dict)))
        return "{" + (t if len(t) <= 70 else t[:67] + "...") + "}"
    if isinstance(v, list):
        return "[%d]" % len(v)
    return str(v)


def diff_values(a, b, path="", out=None, limit=200):
    """Lista de (ruta, valor_a, valor_b) donde a y b no son iguales."""
    if out is None:
        out = []
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a:
            if k in b:
                diff_values(a[k], b[k], "%s.%s" % (path, k) if path else k, out, limit)
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append((path, "%d" % len(a), "%d" % len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            diff_values(x, y, "%s[%d]" % (path, i), out, limit)
        for i in range(min(len(a), len(b)), max(len(a), len(b))):     # elementos de mas en un lado
            if len(out) >= limit:
                break
            out.append(("%s[%d]" % (path, i), _fmt(a[i]) if i < len(a) else "\u2014",
                        _fmt(b[i]) if i < len(b) else "\u2014"))
        return out
    if isinstance(a, Text) and isinstance(b, Text):
        if a.raw != b.raw:
            out.append((path, _fmt(a), _fmt(b)))
        return out
    if a != b:
        out.append((path, _fmt(a), _fmt(b)))
    return out


def same(a, b):
    return not diff_values(a, b, limit=1)


class Comparison:
    """a = servidor, b = cliente (o cualquier par). tables: [(titulo, [fila...])] con
    fila = dict(i, name, state, diffs)."""

    def __init__(self, name, raw_a, raw_b, enc="cp1252"):
        self.name = name
        self.raw_a, self.raw_b = raw_a, raw_b
        self.a = SDataDoc(name, raw_a, enc)
        self.b = SDataDoc(name, raw_b, enc)
        if self.a.kind != self.b.kind:
            raise ValueError("Son SData distintos (%s / %s)" % (self.a.kind, self.b.kind))
        self.same_bytes = self.a.plain == self.b.plain
        self.tables = []
        for ta, tb in zip(self.a.tables, self.b.tables):
            rows = []
            n = max(len(ta.rows), len(tb.rows))
            for i in range(n):
                ra = ta.rows[i][1] if i < len(ta.rows) else None
                rb = tb.rows[i][1] if i < len(tb.rows) else None
                name = ""
                col = ta.name_col
                src = ra if ra is not None else rb
                if col and col in src and isinstance(src[col], Text):
                    name = src[col].text
                if ra is None:
                    rows.append(dict(i=i, name=name, state=ONLY_B, diffs=[]))
                elif rb is None:
                    rows.append(dict(i=i, name=name, state=ONLY_A, diffs=[]))
                else:
                    d = diff_values(ra, rb)
                    rows.append(dict(i=i, name=name, state=DIFF if d else SAME, diffs=d))
            self.tables.append((ta.title, rows))
        # datos que no estan en ninguna tabla (p.ej. QuestLinks de NpcQuest)
        covered = set()
        for t in self.a.tables:
            for m, _r in t.rows[:1]:
                lst = m.get("list")
                if lst is not None:
                    for k, v in self.a.root.items():
                        if v is lst:
                            covered.add(k)
        self.extra = [k for k in self.a.root if k not in covered and k in self.b.root
                      and k not in ("Groups",) and not same(self.a.root[k], self.b.root[k])]
        if self.a.kind == "Item":              # Item: las filas salen de Groups; se compara por fila
            self.extra = [k for k in self.extra if k != "Groups"]

    def counts(self):
        c = {SAME: 0, DIFF: 0, ONLY_A: 0, ONLY_B: 0}
        for _t, rows in self.tables:
            for r in rows:
                c[r["state"]] += 1
        return c

    @property
    def in_sync(self):
        c = self.counts()
        return self.same_bytes or (c[DIFF] == c[ONLY_A] == c[ONLY_B] == 0 and not self.extra)

    # ------------------------------------------------------------ copiar
    def copy_rows(self, table_index, indices, to_b=True):
        """Copia filas (por indice) de un lado al otro. Si el destino no tiene esa fila, se agrega al final.
        Devuelve los bytes nuevos del destino (con su cifrado original)."""
        src, dst = (self.a, self.b) if to_b else (self.b, self.a)
        ts, td = src.tables[table_index], dst.tables[table_index]
        for i in sorted(indices):
            if i >= len(ts.rows):
                continue
            row = ts.rows[i][1]
            if i < len(td.rows):
                meta, old = td.rows[i]
                lst = meta.get("list")
                if lst is not None:
                    for k, r in enumerate(lst):
                        if r is old:
                            lst[k] = deepcopy(row)
                            break
                else:                              # tablas de cantidad fija: copiar campo por campo
                    for k in list(old):
                        old[k] = deepcopy(row[k])
            else:
                lst = td.rows[-1][0].get("list") if td.rows else None
                if lst is None:
                    raise ValueError("No se pueden agregar filas en esta tabla")
                lst.append(deepcopy(row))
        dst.rebuild_tables()
        return dst.to_bytes()

    def copy_all(self, to_b=True):
        """Todo el contenido de un lado, con el cifrado del otro."""
        from . import seed
        src, dst_raw = (self.a, self.raw_b) if to_b else (self.b, self.raw_a)
        return seed.encode_like(dst_raw, src.plain_bytes())

    def copy_root(self, key, to_b=True):
        """Copia un dato general (p.ej. QuestLinks de NpcQuest) de un lado al otro. Devuelve los bytes del destino."""
        src, dst = (self.a, self.b) if to_b else (self.b, self.a)
        dst.root[key] = deepcopy(src.root[key])
        dst.rebuild_tables()
        return dst.to_bytes()
