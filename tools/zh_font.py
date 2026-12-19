"""Chinese 12x12 pixel font atlas for the game's ORIGINAL text renderer (no VWF hooks).

Glyph cells: 21 x 21 per 256x256 4bpp page, 12x12 px each; glyph id g ->
page = g // 441, row = (g % 441) // 21, col = (g % 441) % 21 (same as the original
FT?.TH4 files).  Pages are 256 texels wide (tpages 0x0B + page).

Texel values are 0 (transparent) or 15 (full ink).  The 8 text CLUTs (one per text
attribute) are stored at the bottom of page 0 (rows 252-253, 4 per row, 16 entries
each): 0 = transparent, 1..15 = the attribute colour scaled by k/15.  The game's
CLUT id table (0x80084988) is patched to point there (clut_id()).

Source font: Fusion Pixel 12px monospaced zh_hans (OFL 1.1), BDF.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BDF = os.path.join(ROOT, 'work', 'fonts', 'fusion12-bdf', 'fusion-pixel-12px-monospaced-zh_hans.bdf')

CELL = 12
COLS = 21
ROWS = 21
PER_PAGE = COLS * ROWS            # 441
VRAM_X = 704                      # 16-bit units (the original atlas x: the game loads its own
                                  # 33-word texture at 640..672 which overwrote our glyphs there)
CLUT_Y = 252                      # page 0 rows 252-253 (glyph rows use 0..251)
# text attribute -> colour (same colours as tools/font_atlas.py, taken from the original CLUTs)
ATTR_RGB = [(0x60, 0x60, 0x60), (0xE8, 0xE8, 0xE8), (0xF0, 0xF0, 0x00), (0xE8, 0xE8, 0xE8),
            (0xE8, 0xE8, 0xE8), (0x90, 0x48, 0x48), (0xA8, 0xA0, 0x48), (0xE8, 0xE8, 0xE8)]

_cache = None


def load_bdf(path=BDF):
    """codepoint -> 12 rows of 12 ints (0/1), origin per FONTBOUNDINGBOX 12 12 0 -2."""
    global _cache
    if _cache is not None and path == BDF:
        return _cache
    out = {}
    enc = None
    w = h = xo = yo = 0
    bm = None
    for raw in open(path, encoding='utf8', errors='replace'):
        line = raw.strip()
        if line.startswith('STARTCHAR'):
            enc, bm = None, None
        elif line.startswith('ENCODING'):
            enc = int(line.split()[1])
        elif line.startswith('BBX'):
            p = line.split()
            w, h, xo, yo = int(p[1]), int(p[2]), int(p[3]), int(p[4])
        elif line.startswith('BITMAP'):
            bm = []
        elif line.startswith('ENDCHAR'):
            if enc is not None and enc >= 0 and bm is not None and enc not in out:
                rows = [[0] * 12 for _ in range(12)]
                top = 10 - yo - h                  # FONTBOUNDINGBOX 12 12 0 -2 -> ascent 10
                for yy, hs in enumerate(bm):
                    v = int(hs, 16) if hs else 0
                    nb = len(hs) * 4               # BDF rows are padded to whole bytes (MSB = left)
                    y = top + yy
                    if not (0 <= y < 12):
                        continue
                    for xx in range(w):
                        if (v >> (nb - 1 - xx)) & 1:
                            x = xo + xx
                            if 0 <= x < 12:
                                rows[y][x] = 1
                out[enc] = rows
            enc, bm = None, None
        elif bm is not None and line and all(c in '0123456789abcdefABCDEF' for c in line):
            bm.append(line)
    if path == BDF:
        _cache = out
    return out


def glyph(ch):
    """12x12 bitmap rows (0/1) for a character, or None when the BDF has no such glyph."""
    g = load_bdf().get(ord(ch))
    return g


def clut_words(rgb):
    out = [0]
    r, g, b = rgb
    for k in range(1, 16):
        a = k / 15.0
        c = (int(r * a) >> 3) | ((int(g * a) >> 3) << 5) | ((int(b * a) >> 3) << 10)
        out.append(c if c else 0x8000)
    return out


def clut_pos(attr):
    return VRAM_X + (attr % 4) * 16, CLUT_Y + attr // 4


def clut_id(attr):
    x, y = clut_pos(attr)
    return (y << 6) | (x >> 4)


def clut_ids():
    return [clut_id(a) for a in range(8)]


def make_atlas(chars, pages=3, extra=None, page_map=None):
    """chars: list of characters in glyph-id order.  extra: {char: 12x12 bitmap} fallback.
    page_map: optional [glyph page -> image page] permutation (the atlas image is loaded
    contiguously into VRAM, so a glyph page can be moved to a different VRAM slot).
    Returns (th4_bytes, {char: glyph_id})."""
    cap = pages * PER_PAGE
    if len(chars) > cap:
        raise ValueError('atlas needs %d glyphs, capacity %d (%d pages)' % (len(chars), cap, pages))
    tex_w = pages * 256
    data = bytearray(tex_w * 256 // 2)

    def put(x, y, v):
        i = y * tex_w + x
        if i % 2 == 0:
            data[i // 2] = (data[i // 2] & 0xF0) | (v & 15)
        else:
            data[i // 2] = (data[i // 2] & 0x0F) | ((v & 15) << 4)

    gid = {}
    for idx, ch in enumerate(chars):
        page, r = divmod(idx, PER_PAGE)
        if page_map:
            page = page_map[page]
        row, col = divmod(r, COLS)
        x0, y0 = page * 256 + col * CELL, row * CELL
        bm = glyph(ch)
        if bm is None and extra:
            bm = extra.get(ch)
        if bm is None:
            raise ValueError('no glyph for %r (U+%04X)' % (ch, ord(ch)))
        for y in range(CELL):
            rr = bm[y]
            for x in range(CELL):
                if rr[x]:
                    put(x0 + x, y0 + y, 15)
        gid[ch] = idx
    for attr, rgb in enumerate(ATTR_RGB):
        x, y = clut_pos(attr)
        # x is a VRAM word (16-bit) column: one word = 2 bytes in the 4bpp texture row
        off = y * (tex_w // 2) + (x - VRAM_X) * 2
        data[off:off + 32] = __import__('struct').pack('<16H', *clut_words(rgb))
    return bytes(data), gid


BLOCK_X = (704, 576)     # VRAM x (word columns) of the two atlas blocks: 3 pages at 704
                         # (the original font area) + 1 page at 576 (free in the dialogue
                         # and map screens).  VRAM 896..1024 belongs to the game (portraits
                         # in dialogue, the map picture at 960..1024) and must not be used.


def make_atlas_blocks(chars, blocks=(3, 1), extra=None):
    """Atlas split into two blocks loaded at different VRAM x positions (BLOCK_X).
    Block 0 = pages 0..blocks[0]-1 (pages*256 texels wide), block 1 = the rest.
    Returns (th4_bytes = block0 + block1, {char: glyph_id}).  CLUTs live in block 0."""
    import struct
    cap = sum(blocks) * PER_PAGE
    if len(chars) > cap:
        raise ValueError('atlas needs %d glyphs, capacity %d' % (len(chars), cap))
    gid = {}
    out = bytearray()
    page_base = 0
    for bi, nb in enumerate(blocks):
        tex_w = nb * 256
        data = bytearray(tex_w * 256 // 2)

        def put(x, y, v, data=data, tex_w=tex_w):
            i = y * tex_w + x
            if i % 2 == 0:
                data[i // 2] = (data[i // 2] & 0xF0) | (v & 15)
            else:
                data[i // 2] = (data[i // 2] & 0x0F) | ((v & 15) << 4)

        lo, hi = page_base * PER_PAGE, min(len(chars), (page_base + nb) * PER_PAGE)
        for idx in range(lo, hi):
            ch = chars[idx]
            page, r = divmod(idx - lo, PER_PAGE)
            row, col = divmod(r, COLS)
            x0, y0 = page * 256 + col * CELL, row * CELL
            bm = glyph(ch)
            if bm is None and extra:
                bm = extra.get(ch)
            if bm is None:
                raise ValueError('no glyph for %r (U+%04X)' % (ch, ord(ch)))
            for y in range(CELL):
                rr = bm[y]
                for x in range(CELL):
                    if rr[x]:
                        put(x0 + x, y0 + y, 15)
            gid[ch] = idx
        if bi == 0:
            for attr, rgb in enumerate(ATTR_RGB):
                x, y = clut_pos(attr)
                off = y * (tex_w // 2) + (x - BLOCK_X[0]) * 2
                data[off:off + 32] = struct.pack('<16H', *clut_words(rgb))
        out += data
        page_base += nb
    return bytes(out), gid


if __name__ == '__main__':
    import sys
    for ch in sys.argv[1:] or ['吸', 'A', '，', '血']:
        g = glyph(ch)
        print(repr(ch), 'None' if g is None else '')
        if g:
            for r in g:
                print(''.join('#' if v else '.' for v in r))
