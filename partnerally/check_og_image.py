#!/usr/bin/env python3
"""For every page in partnerally.com/sitemap.xml, fetch its og:image and measure
how much of it is visible when a link preview draws it on a white card.
Fails when under 5% of pixels differ visibly from white.

  python3 check_og_image.py          # live, exit 1 on any blank preview
  python3 check_og_image.py --test   # fixture tests, no network

Stdlib only (decodes 8-bit RGB/RGBA PNGs, plain or interlaced; other formats are treated as opaque).
Independent sample by Kanishk Thakar; not affiliated with PartnerAlly.
"""
import re, struct, sys, urllib.request, zlib

SITEMAP = "https://partnerally.com/sitemap.xml"
UA = {"User-Agent": "Mozilla/5.0"}
MIN_VISIBLE = 5.0   # percent of pixels
DELTA = 40          # how far from white (0-255) counts as visible


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()


def _unfilter(raw, pos, w, h, ch):
    stride, rows, prev = w * ch, [], bytearray(w * ch)
    for y in range(h):
        f, line = raw[pos], bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        for i in range(stride):
            a = line[i - ch] if i >= ch else 0
            b, c = prev[i], (prev[i - ch] if i >= ch else 0)
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line); prev = line
    return rows, pos


ADAM7 = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]


def png_pixels(data):
    """Return (width, height, channels, rows) for 8-bit RGB/RGBA PNGs (plain or Adam7), else None."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, idat = 8, b""
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
            if depth != 8 or ctype not in (2, 6):
                return None
            ch = 4 if ctype == 6 else 3
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    raw = zlib.decompress(idat)
    if not inter:
        return (w, h, ch) + (_unfilter(raw, 0, w, h, ch)[0],)
    out, pos = [bytearray(w * ch) for _ in range(h)], 0
    for x0, y0, dx, dy in ADAM7:
        pw, ph = (w - x0 + dx - 1) // dx, (h - y0 + dy - 1) // dy
        if pw <= 0 or ph <= 0:
            continue
        rows, pos = _unfilter(raw, pos, pw, ph, ch)
        for j, r in enumerate(rows):
            y = y0 + j * dy
            for i in range(pw):
                x = x0 + i * dx
                out[y][x * ch:(x + 1) * ch] = r[i * ch:(i + 1) * ch]
    return w, h, ch, out


def visible_on_white(data, step=4):
    """Percent of sampled pixels that differ visibly from white after compositing on white."""
    px = png_pixels(data)
    if px is None:
        return 100.0
    w, h, ch, rows = px
    seen = vis = 0
    for y in range(0, h, step):
        r = rows[y]
        for x in range(0, w, step):
            o = x * ch
            alpha = r[o + 3] if ch == 4 else 255
            darkest = min(r[o], r[o + 1], r[o + 2])
            seen += 1
            vis += (255 - darkest) * alpha / 255 > DELTA
    return 100.0 * vis / seen


def og_image(html):
    m = re.search(r'<meta[^>]*(?:property="og:image"[^>]*content="([^"]+)"|content="([^"]+)"[^>]*property="og:image")', html)
    return (m.group(1) or m.group(2)).replace("&amp;", "&") if m else None


def live():
    pages = re.findall(r"<loc>([^<]+)</loc>", get(SITEMAP).decode())
    cache, bad = {}, 0
    for p in pages:
        img = og_image(get(p).decode("utf-8", "replace"))
        if img not in cache:
            cache[img] = visible_on_white(get(img)) if img else 0.0
        v = cache[img]
        blank = v < MIN_VISIBLE
        bad += blank
        print("%s %-42s %5.1f%% visible on white  %s" % ("FAIL" if blank else "ok  ", p.replace("https://partnerally.com", "") or "/", v, (img or "no og:image")[-45:]))
    print("%d pages checked, %d with a blank preview image" % (len(pages), bad))
    return 1 if bad else 0


def png(w, h, rgba_fn):
    raw = b"".join(b"\x00" + b"".join(bytes(rgba_fn(x, y)) for x in range(w)) for y in range(h))
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def test():
    white_logo = png(40, 20, lambda x, y: (245, 245, 245, 255) if 10 <= x < 30 else (0, 0, 0, 0))
    dark_logo = png(40, 20, lambda x, y: (20, 20, 20, 255) if 10 <= x < 30 else (0, 0, 0, 0))
    dark_card = png(40, 20, lambda x, y: (8, 9, 12, 255))
    cases = [
        ("white logo on transparent is blank", visible_on_white(white_logo, 1) == 0.0),
        ("dark logo on transparent is visible", abs(visible_on_white(dark_logo, 1) - 50.0) < 0.1),
        ("dark opaque card is fully visible", visible_on_white(dark_card, 1) == 100.0),
        ("non-PNG (JPEG) treated as opaque", visible_on_white(b"\xff\xd8\xff\xe0rest") == 100.0),
        ("og:image found, content-first attribute order",
         og_image('<meta content="https://x/a.png" property="og:image">') == "https://x/a.png"),
        ("og:image found, property-first and &amp; decoded",
         og_image('<meta property="og:image" content="https://x/a.jpg?w=1&amp;h=2">') == "https://x/a.jpg?w=1&h=2"),
    ]
    for name, ok in cases:
        print(("pass " if ok else "FAIL ") + name)
    failed = sum(not ok for _, ok in cases)
    print("pass %d, fail %d" % (len(cases) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
