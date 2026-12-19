"""Genera los iconos del SAH Tool (icon\\sah_tool.ico) y del updater (updater_skin\\icon.ico),
con todos los tamanos de Windows (16 a 256). Necesita Pillow:  python tools\\make_icons.py"""
from PIL import Image, ImageDraw, ImageFilter

SIZES = [16, 24, 32, 48, 64, 128, 256]
SS = 4  # supersampling


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def base(n, top, bottom, edge, simple):
    """Fondo: cuadrado redondeado con degradado vertical y borde dorado."""
    S = n * SS
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        gd.line([(0, y), (S, y)], fill=lerp(top, bottom, y / S) + (255,))
    mask = Image.new("L", (S, S), 0)
    pad = int(S * (0.02 if simple else 0.04))
    r = int(S * 0.2)
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad, S - pad - 1, S - pad - 1], r, fill=255)
    im.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(im)
    w = max(SS, int(S * (0.045 if simple else 0.03)))
    d.rounded_rectangle([pad, pad, S - pad - 1, S - pad - 1], r, outline=edge + (255,), width=w)
    _MASK[S] = mask
    _EDGE[S] = ([pad, pad, S - pad - 1, S - pad - 1], r, edge + (255,), w)
    return im, d, S


_MASK = {}
_EDGE = {}


def finish(im, n):
    """Recorta todo (brillos y halos incluidos) a la forma del icono y achica."""
    from PIL import ImageChops
    S = im.size[0]
    box, r, col, w = _EDGE[S]
    ImageDraw.Draw(im).rounded_rectangle(box, r, outline=col, width=w)   # borde siempre encima
    im.putalpha(ImageChops.multiply(im.getchannel("A"), _MASK[S]))
    return im.resize((n, n), Image.LANCZOS)


# ------------------------------------------------------------------ SAH Unpacker Tool
def sah_icon(n):
    simple = n <= 32
    im, d, S = base(n, (32, 44, 86), (8, 11, 26), (214, 170, 72), simple)
    cx, cy = S * 0.5, S * (0.60 if not simple else 0.58)
    a = S * (0.27 if not simple else 0.31)          # medio ancho del cubo
    h = a * 0.58                                     # alto de la cara superior (isometrico)
    v = a * 1.0                                      # alto de las caras laterales
    # cara superior, izquierda y derecha
    t0 = (cx, cy - h * 1.5); t1 = (cx + a, cy - h); t2 = (cx, cy - h * 0.5); t3 = (cx - a, cy - h)
    l = [t3, t2, (t2[0], t2[1] + v), (t3[0], t3[1] + v)]
    r = [t2, t1, (t1[0], t1[1] + v), (t2[0], t2[1] + v)]
    d.polygon(l, fill=(176, 128, 42, 255))
    d.polygon(r, fill=(122, 84, 24, 255))
    d.polygon([t0, t1, t2, t3], fill=(238, 196, 96, 255))
    ol = (60, 38, 8, 255)
    lw = max(SS, int(S * 0.012))
    for poly in (l, r, [t0, t1, t2, t3]):
        d.line(poly + [poly[0]], fill=ol, width=lw, joint="curve")
    if not simple:
        # cinta del paquete
        mid_t = ((t0[0] + t3[0]) / 2, (t0[1] + t3[1]) / 2), ((t1[0] + t2[0]) / 2, (t1[1] + t2[1]) / 2)
        d.line(mid_t, fill=(130, 90, 26, 255), width=int(S * 0.03))
        ml = ((t3[0] + t2[0]) / 2, (t3[1] + t2[1]) / 2)
        d.line([ml, (ml[0], ml[1] + v)], fill=(120, 82, 22, 255), width=int(S * 0.03))
    # flecha saliendo hacia arriba (desempaquetar)
    ax, ay0, ay1 = cx, t0[1] - S * (0.02 if not simple else 0.0), S * (0.13 if not simple else 0.12)
    aw = S * (0.06 if not simple else 0.09)
    head = S * (0.13 if not simple else 0.17)
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    arrow = [(ax - aw, ay0), (ax - aw, ay1 + head), (ax - head * 1.15, ay1 + head), (ax, ay1),
             (ax + head * 1.15, ay1 + head), (ax + aw, ay1 + head), (ax + aw, ay0)]
    if not simple:
        gd.polygon(arrow, fill=(120, 220, 255, 170))
        glow = glow.filter(ImageFilter.GaussianBlur(S * 0.03))
        im.alpha_composite(glow)
        d = ImageDraw.Draw(im)
    d.polygon(arrow, fill=(150, 230, 255, 255), outline=(20, 60, 90, 255))
    if not simple:
        d.polygon([(ax - aw * 0.35, ay0), (ax - aw * 0.35, ay1 + head * 1.1), (ax, ay1 + head * 0.35),
                   (ax, ay0)], fill=(225, 248, 255, 255))
    return finish(im, n)


# ------------------------------------------------------------------ Shaiya Updater
def upd_icon(n):
    simple = n <= 32
    im, d, S = base(n, (52, 38, 120), (9, 7, 22), (214, 170, 72), simple)
    if not simple:
        # estrellas
        import random
        rnd = random.Random(4)
        for _ in range(14):
            x, y = rnd.uniform(0.12, 0.88) * S, rnd.uniform(0.1, 0.45) * S
            s = rnd.choice((0.006, 0.008, 0.011)) * S
            d.ellipse([x - s, y - s, x + s, y + s], fill=(235, 235, 255, 220))
        # luna creciente con halo
        mx, my, mr = S * 0.70, S * 0.29, S * 0.14
        halo = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse([mx - mr * 1.8, my - mr * 1.8, mx + mr * 1.8, my + mr * 1.8], fill=(150, 130, 255, 90))
        halo = halo.filter(ImageFilter.GaussianBlur(S * 0.05))
        im.alpha_composite(halo)
        moon = Image.new("RGBA", im.size, (0, 0, 0, 0))
        md = ImageDraw.Draw(moon)
        md.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(246, 236, 206, 255))
        md.ellipse([mx - mr * 0.55, my - mr * 1.15, mx + mr * 1.35, my + mr * 0.75], fill=(0, 0, 0, 0))
        im.alpha_composite(moon)
        d = ImageDraw.Draw(im)
    # bandeja + flecha de descarga dorada
    cx = S * 0.5
    tw = S * (0.27 if not simple else 0.33)
    ty = S * (0.80 if not simple else 0.82)
    th = S * (0.10 if not simple else 0.12)
    lw = int(S * (0.055 if not simple else 0.085))
    d.line([(cx - tw, ty - th), (cx - tw, ty), (cx + tw, ty), (cx + tw, ty - th)],
           fill=(238, 196, 96, 255), width=lw, joint="curve")
    a_top = S * (0.33 if not simple else 0.16)
    a_tip = S * (0.72 if not simple else 0.70)
    aw = S * (0.065 if not simple else 0.085)
    head = S * (0.16 if not simple else 0.22)
    arrow = [(cx - aw, a_top), (cx - aw, a_tip - head), (cx - head * 1.05, a_tip - head), (cx, a_tip),
             (cx + head * 1.05, a_tip - head), (cx + aw, a_tip - head), (cx + aw, a_top)]
    if not simple:
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).polygon(arrow, fill=(255, 200, 90, 160))
        glow = glow.filter(ImageFilter.GaussianBlur(S * 0.035))
        im.alpha_composite(glow)
        d = ImageDraw.Draw(im)
    d.polygon(arrow, fill=(240, 198, 92, 255), outline=(80, 52, 10, 255))
    if not simple:
        d.polygon([(cx - aw * 0.4, a_top), (cx - aw * 0.4, a_tip - head * 0.95), (cx, a_tip - head * 0.45),
                   (cx, a_top)], fill=(255, 236, 170, 255))
    return finish(im, n)


def save(fn, maker, out_ico, out_png):
    imgs = {n: maker(n) for n in SIZES}
    imgs[256].save(out_ico, format="ICO", sizes=[(n, n) for n in SIZES],
                   append_images=[imgs[n] for n in SIZES[:-1]])
    imgs[256].save(out_png)
    # hoja de vista previa con todos los tamanos sobre claro y oscuro
    W = sum(SIZES) + 10 * (len(SIZES) + 1)
    sheet = Image.new("RGBA", (W, 2 * 276), (240, 240, 240, 255))
    ImageDraw.Draw(sheet).rectangle([0, 276, W, 552], fill=(32, 32, 36, 255))
    x = 10
    for n in SIZES:
        for row in (0, 1):
            sheet.alpha_composite(imgs[n], (x, row * 276 + 10 + (256 - n)))
        x += n + 10
    sheet.save(fn)


if __name__ == "__main__":
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(root, "icon"), exist_ok=True)
    os.makedirs(os.path.join(root, "updater_skin"), exist_ok=True)
    save(os.path.join(root, "tools", "sah_tool_preview.png"), sah_icon,
         os.path.join(root, "icon", "sah_tool.ico"), os.path.join(root, "tools", "sah_tool_256.png"))
    save(os.path.join(root, "tools", "updater_preview.png"), upd_icon,
         os.path.join(root, "updater_skin", "icon.ico"), os.path.join(root, "tools", "updater_256.png"))
    print("Iconos: icon\\sah_tool.ico y updater_skin\\icon.ico")
