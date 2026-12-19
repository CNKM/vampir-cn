"""Build the Chinese disc image: original 12x12 text renderer, Chinese pixel-font atlas, no VWF hooks.

    python tools/build_zh.py --version 0.1.0-zh [--pages 3|4|5] [--out work/output/zh]

Inputs:
  work/source/disc/                 original files (tools/extract_iso.py)
  work/translation/zh/rows/*.json   rows with 'zh' (tools/zh_slices.py apply); untranslated rows fall back to 'jp'
  work/fonts/fusion12-bdf/          Fusion Pixel 12px monospaced zh_hans BDF (OFL 1.1)
Outputs: work/output/<version>/Vampir (Chinese v<version>).cue/.bin + Track 2 copy
"""
import argparse
import json
import os
import shutil
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import masm  # noqa: E402
import talk  # noqa: E402
import vtext  # noqa: E402
import zh_font  # noqa: E402
from build_disc import Disc  # noqa: E402
from stc import Stc  # noqa: E402
from strpatch import Image  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'source', 'disc')
TR = os.path.join(ROOT, 'work', 'translation', 'zh')
TRACK1 = os.path.join(ROOT, 'dist', 'Vampire - Kyuuketsuki Densetsu (Japan) (Track 1).bin')
TRACK2 = os.path.join(ROOT, 'dist', 'Vampire - Kyuuketsuki Densetsu (Japan) (Track 2).bin')
OVL = 0x800CB800
OVL_LIMIT = 0x800EE800
OVL_TOP = 0x800ED800
EXE_BASE = 0x80010000
CODE_BASE = 0x800C6E00
CODE_LIMIT = 0x800CB800
WTAB = 0x800CA000                  # relocated glyph width table (pages*441 bytes)
WTAB_SITES = [(0x80044514, 0x80044518), (0x80044C4C, 0x80044C50), (0x80045018, 0x80045020),
              (0x80045360, 0x80045364), (0x80045704, 0x80045708), (0x80045EB4, 0x80045EBC)]
STC_LIMIT = 0x34000
STRCAT = 0x8006109C

OVERLAYS = ['DC/OPN.BIN', 'DC/MCX.BIN', 'DC/END.BIN',
            'M0/C/M0A.BIN', 'M0/C/M0B.BIN', 'M0/C/EP0.BIN', 'M0/C/PR0.BIN',
            'M1/C/M1A.BIN', 'M1/C/M1B.BIN', 'M1/C/EP1.BIN', 'M1/C/PR1.BIN',
            'M2/C/M2A.BIN', 'M2/C/M2B.BIN', 'M2/C/EP2.BIN', 'M2/C/PR2.BIN']
STCS = ['M0/C/M0.STC', 'M1/C/M1.STC', 'M2/C/M2.STC']
CH_FILES = {
    'M0': ['M0/C/M0.STC', 'M0/C/PR0.BIN', 'M0/C/M0A.BIN', 'M0/C/M0B.BIN', 'M0/C/EP0.BIN', 'DC/OPN.BIN'],
    'M1': ['M1/C/PR1.BIN', 'M1/C/M1.STC', 'M1/C/M1A.BIN', 'M1/C/M1B.BIN', 'M1/C/EP1.BIN'],
    'M2': ['M2/C/PR2.BIN', 'M2/C/M2.STC', 'M2/C/M2A.BIN', 'M2/C/M2B.BIN', 'M2/C/EP2.BIN'],
}
SHARED_FILES = ['SLPS_019.32', 'DC/MCX.BIN', 'DC/END.BIN']
RESIDENT_TEXT = ['M0/C/M0B.BIN', 'M1/C/M1B.BIN', 'M2/C/M2B.BIN']

# 起名网格沿用拉丁字母（原版是 5x18 个片假名，OPN.BIN@12B8，最后 2 格是「決定」）。
# 2026-12-19 试过换成 88 个汉字 + 「确定」，用户决定起名输入还是用英文，已改回。
NAME_GRID = ('ABCDE' 'FGHIJ' 'KLMNO' 'PQRST' 'UVWXY' "Z.,'-" '01234' '56789' '!?&  '
             'abcde' 'fghij' 'klmno' 'pqrst' 'uvwxy' '     ' '     ' '     ' '   ') + 'OK'
GRID_ID = 'OPN.BIN@12B8'
GRID_MESSAGE = '请给出名字。'
LETTER_ROWS = {'OPN.BIN@13A8', 'OPN.BIN@13B8',
               'MCX.BIN@9B4', 'MCX.BIN@9C8', 'MCX.BIN@9D0', 'MCX.BIN@9E0', 'MCX.BIN@9EC', 'MCX.BIN@9F0',
               'MCX.BIN@24', 'MCX.BIN@1C', 'MCX.BIN@34', 'MCX.BIN@30'}
JAL_STRCAT = 0x0C000000 | (STRCAT >> 2 & 0x3FFFFFF)

FAILED = []


def rows_file(name):
    return os.path.join(TR, 'rows', name.replace('/', '_') + '.json')


def load_rows(name):
    p = rows_file(name)
    return json.load(open(p, encoding='utf8')) if os.path.exists(p) else []


def text_of(r):
    """zh text when translated, jp otherwise; LETTER_ROWS use the English (full-width) text."""
    if r['id'] in LETTER_ROWS:
        return r.get('en') or ''
    if r.get('zh_done'):
        return r.get('zh') or ''
    return r.get('jp') or ''


def fw(ch):
    """full-width form used by the name grid / memory-card title (Shift-JIS letters)."""
    if ch == ' ':
        return '\u3000'
    if '!' <= ch <= '~':
        return chr(ord(ch) + 0xFEE0)
    return ch


class Codes:
    """global char -> 2-byte code book + tokenizer (token id = char id)."""

    def __init__(self):
        self.chars = []
        self.index = {}
        self.code = []
        self.by_code = {}
        self.next = 0xE000

    def add(self, ch, code=None):
        if ch in self.index:
            return self.index[ch]
        if code is None:
            code = self._alloc()
        i = len(self.chars)
        self.chars.append(ch)
        self.index[ch] = i
        self.code.append(code)
        self.by_code[code] = i
        return i

    def _alloc(self):
        while True:
            c = self.next
            self.next += 1
            if c & 0xFF == 0:
                continue
            b = struct.pack('<H', c)
            if b not in self.by_code:
                return b

    def tokenize(self, text):
        return [self.add(c) for c in text]

    def sjis(self, ids):
        return b''.join(self.code[i] for i in ids)

    def enc(self, text):
        return self.sjis(self.tokenize(text))


def letters_sjis(codes, text):
    return b''.join(codes.enc(fw(c)) for c in text)


def field(codes, text, size=24):
    b = codes.enc(text) if text else b''
    if len(b) > size - 2:
        raise ValueError('%r does not fit a %d-byte field (%d)' % (text, size, len(b)))
    return b.ljust(size, b'\0')


def mcx_code(codes, syms):
    dd = codes.enc(fw('D'))
    imm = dd[0] | dd[1] << 8
    jal = lambda t: struct.pack('<I', 0x0C000000 | (t >> 2 & 0x3FFFFFF))
    nop = bytes(4)
    p = [(0x800CC1C4, bytes(1)),
         (0x800CEF20, nop),
         (0x800CF1E0, struct.pack('<I', 0x34030000 | imm)),
         (0x800CF1E4, nop),
         (0x800CF1EC, struct.pack('<I', 0xAC430000)),
         (0x800CF224, nop), (0x800CF2AC, nop),
         (0x800CF314, nop), (0x800CF374, nop),
         (0x800CF3BC, jal(syms['MCX_DAY']))]
    src = open(os.path.join(SRC, 'DC', 'MCX.BIN'), 'rb').read()
    word = lambda a: struct.unpack_from('<I', src, a - OVL)[0]
    for a in (0x800CEF20, 0x800CF224, 0x800CF2AC, 0x800CF314, 0x800CF374, 0x800CF3BC):
        assert word(a) == JAL_STRCAT, hex(a)
    assert src[0x800CC1C4 - OVL:0x800CC1C7 - OVL] == bytes((0x81, 0x69, 0))
    assert word(0x800CF1E4) == 0x9063BFFC and word(0x800CF1EC) == 0xA0430000
    return p


MCX_DAY_SRC = """
MCX_DAY:
    addiu $sp, $sp, -24
    sw $ra, 16($sp)
    jal STRCAT
    sw $a0, 20($sp)
    lw $a1, 20($sp)
    jal STRCAT
    addiu $a0, $sp, 56
    lw $ra, 16($sp)
    jr $ra
    addiu $sp, $sp, 24
"""


def build_strings(name, data, base, codes, pool=None, limit=None, resident=None):
    img = Image(data, base, pool=pool, limit=limit)
    n = 0
    rows = load_rows(name)
    rows.sort(key=lambda r: not any(x[0] == 'code' for x in r.get('refs', [])))
    for r in rows:
        if 'off' not in r:
            continue
        if r['id'] == GRID_ID:
            b = letters_sjis(codes, NAME_GRID) + codes.enc(GRID_MESSAGE)
            assert len(b) <= r['size'], len(b)
            o = r['off']
            img.data[o:o + r['size'] + 1] = b.ljust(r['size'] + 1, b'\x00')
            n += 1
            continue
        t = text_of(r)
        if t is None:
            continue
        if 'field' in r:
            b = codes.enc(t)
            if len(b) >= r['field']:
                FAILED.append((r['id'], t, len(b), r['field'] - 1))
                continue
            o = r['off']
            img.data[o:o + r['field']] = b + bytes(r['field'] - len(b))
            n += 1
            continue
        if r['id'] in LETTER_ROWS:
            b = letters_sjis(codes, t)
        else:
            b = codes.enc(t)
        if resident and t in resident:
            try:
                img.repoint(base + r['off'], resident[t], r['refs'])
                n += 1
            except ValueError:
                FAILED.append((r['id'], t, len(b), r.get('slot', r['size'])))
            continue
        try:
            img.relocate(base + r['off'], b, r['refs'], old_size=r.get('slot', r['size']))
        except ValueError:
            FAILED.append((r['id'], t, len(b), r.get('slot', r['size'])))
            continue
        n += 1
    return img, n


def build_stc(orig, codes, strings, names, jobs, glyph_of, extra=()):
    s = Stc.__new__(Stc)
    s.d = orig
    s.rec_off, s.tab_off, s.txt_off, s.nvill = struct.unpack_from('<4I', orig, 0)
    n_str = len(strings)
    rec = bytearray(orig[s.rec_off:s.tab_off])
    nrec = struct.unpack_from('<I', rec, 0)[0]
    for i in range(nrec):
        r = 4 + i * 0x44
        rec[r + 2:r + 0x1a] = field(codes, names[i])
        rec[r + 0x1a:r + 0x32] = field(codes, jobs[i])
    ids = [codes.tokenize(t) for t in strings]
    cnt = Counter()
    for x in ids:
        cnt.update(x)
    order = sorted(cnt.keys(), key=lambda t: (-cnt[t], t))
    # the runtime encoder looks every 2-byte code of a string up in this table, so it must
    # also hold the characters that only occur in overlay text (OPN/MCX/END and the
    # chapter overlays share this table); append everything the chapter's atlas has.
    have = set(order)
    for ch in extra:
        t = codes.index.get(ch)
        if t is not None and t not in have:
            have.add(t)
            order.append(t)
    if len(order) + 1 > len(codes.chars):
        pass
    P = vtext.best_params([cnt[t] for t in order], len(strings))
    term = 16 - P[0]
    pos = {t: i for i, t in enumerate(order)}
    nibs = []
    starts = []
    for t in ids:
        starts.append(len(nibs))
        for tok in t:
            i = pos[tok]
            nibs += vtext.encode_code(i if i < term else i + 1, P)
        nibs += vtext.encode_code(term, P)
    head = 8 * n_str
    offs = b''.join(struct.pack('<I', head + st - 8 * k) for k, st in enumerate(starts))
    if len(nibs) % 2:
        nibs.append(0)
    body = bytes((nibs[i] << 4) | nibs[i + 1] for i in range(0, len(nibs), 2))
    table = bytearray(bytes([P[0], P[1], P[2], 0x10]))
    for t in order:
        ch = codes.chars[t]
        if ch not in glyph_of:
            raise ValueError('char %r has no glyph in this chapter' % ch)
        table += struct.pack('<H', glyph_of[ch]) + codes.code[t]
    tab_off = s.rec_off + len(rec)
    txt_off = tab_off + len(table)
    out = struct.pack('<3I', s.rec_off, tab_off, txt_off) + bytes(rec) + bytes(table) + offs + body
    if len(out) > STC_LIMIT:
        raise ValueError('STC too large: 0x%X > 0x%X' % (len(out), STC_LIMIT))
    return out, P, len(order), term


def verify_stc(data, codes, strings):
    s = Stc.__new__(Stc)
    s.d = data
    s.rec_off, s.tab_off, s.txt_off = struct.unpack_from('<3I', data, 0)
    s.P = list(data[s.tab_off:s.tab_off + 4])
    s.table = []
    o = s.tab_off + 4
    while o + 4 <= s.txt_off:
        s.table.append((struct.unpack_from('<H', data, o)[0], data[o + 2:o + 4]))
        o += 4
    for k, t in enumerate(strings):
        got = ''.join(codes.chars[codes.by_code[s.table[i][1]]] for i in s.codes(k))
        if got != t:
            raise AssertionError('string %d: %r != %r' % (k, got, t))
    return True


def build(version, pages, out_root):
    out_dir = os.path.join(ROOT, 'work', 'output', version) if out_root is None else out_root
    os.makedirs(out_dir, exist_ok=True)

    # ---------------------------------------------------------------- gather text
    codes = Codes()
    fullwidth = set()
    # 全角拉丁字（起名网格、LETTER_ROWS 里的英文名）用原来的 Shift-JIS 码；汉字没有 SJIS 码，
    # 走下面的 add_text（0xE0xx 码），不放进 fullwidth（否则会被塞进 prefix 挤掉字库）
    for c in NAME_GRID:
        if vtext.fullwidth_sjis(fw(c)) is not None:
            fullwidth.add(fw(c))
    for c in fw('D'):
        fullwidth.add(c)
    for name in OVERLAYS + ['SLPS_019.32']:
        for r in load_rows(name):
            if r['id'] in LETTER_ROWS:
                fullwidth |= {fw(c) for c in text_of(r) if vtext.fullwidth_sjis(fw(c)) is not None}
    for c in sorted(fullwidth):
        codes.add(c, vtext.fullwidth_sjis(c))
    if None in [codes.code[codes.index[c]] for c in fullwidth if c not in ('\u3000',)]:
        raise SystemExit('fullwidth char without SJIS code')

    freq = {}

    def add_text(t, w=1):
        for c in t:
            codes.add(c)
            freq[c] = freq.get(c, 0) + w

    shared = set()
    chsets = {k: set() for k in CH_FILES}
    for name in SHARED_FILES:
        # system / memory-card UI strings are seen by the player in every session: weight
        # them so their characters (槽/勿/拔 ...) are never trimmed as 'rare'
        w_ = 50 if name in ('DC/MCX.BIN', 'SLPS_019.32') else 1
        for r in load_rows(name):
            if r['id'] in GRID_ID:
                continue
            t = text_of(r)
            add_text(t, w_)
            shared |= set(t)
            for v in (r.get('zh_variants') or []):
                add_text(v.get('zh', ''))
                shared |= set(v.get('zh', ''))
    add_text(GRID_MESSAGE)
    shared |= set(GRID_MESSAGE)
    for ch, names in CH_FILES.items():
        for name in names:
            for r in load_rows(name):
                if r['id'] in GRID_ID:
                    continue
                t = text_of(r)
                add_text(t)
                chsets[ch] |= set(t)
                for v in (r.get('zh_variants') or []):
                    add_text(v.get('zh', ''))
                    chsets[ch] |= set(v.get('zh', ''))
    # only the ASCII characters the text actually uses (the full 95-char range wasted ~70 of
    # the 2205 glyph slots per chapter: at 11417/22119 rows translated M1 already needed 2218)
    used_all = set(shared)
    for s in chsets.values():
        used_all |= s
    ascii_all = [chr(c) for c in range(0x20, 0x7F) if chr(c) in used_all]
    prefix = ascii_all + sorted(fullwidth | {'□'})
    # full-width chars are already in codes (SJIS codes)
    for c in prefix:
        codes.add(c)
    # widths: ASCII 6 px (BDF DWIDTH), everything else 12
    widths = [6 if ord(c) < 0x80 else 12 for c in prefix]
    if len(prefix) > 1323:
        raise SystemExit('prefix too long')

    # ---------------------------------------------------------------- atlases
    files = {}
    gids = {}
    for i, ch in enumerate(('M0', 'M1', 'M2')):
        rest = sorted((shared | chsets[ch]) - set(prefix), key=lambda c: (-freq.get(c, 0), c))
        chars = prefix + rest
        cap = pages * zh_font.PER_PAGE
        print('%s: %d glyphs (prefix %d + %d) / capacity %d' % (ch, len(chars), len(prefix), len(rest), cap))
        dropped = set()
        if len(chars) > cap:
            # 4-page layout: 3 pages at VRAM 704..896 (the original font area) + 1 page at
            # 576..640.  VRAM 896..1024 belongs to the game (portraits in the dialogue
            # scenes, the map picture at 960..1024) and must stay free.  1764 slots -> the
            # rarest characters of this chapter are dropped and drawn as a placeholder.
            need = cap - len(prefix)
            keep = sorted(rest, key=lambda c: (-freq.get(c, 0), c))[:need]
            dropped = set(rest) - set(keep)
            chars = prefix + sorted(keep, key=lambda c: (-freq.get(c, 0), c))
            print('%s: trimmed %d rare glyphs (min kept freq %d)'
                  % (ch, len(dropped), min(freq.get(c, 0) for c in keep)))
            if os.environ.get('ZH_DUMP_DROPPED'):
                _rep = {'dropped': sorted(dropped), 'freq': {c: freq.get(c, 0) for c in dropped}, 'rows': []}
                for _n in SHARED_FILES + CH_FILES[ch]:
                    for _r in load_rows(_n):
                        _t = text_of(_r)
                        if _t and any(c in dropped for c in _t):
                            _rep['rows'].append({'file': _n, 'id': _r['id'], 'zh': _t})
                json.dump(_rep, open(os.path.join(ROOT, 'work', 'zh_dropped_%s.json' % ch), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        th4, gid = zh_font.make_atlas_blocks(chars, blocks=(3, 1) if pages == 4 else (3,))
        if dropped:
            ph = None
            for c in ('□', '?', '？', '。', '·'):
                if c in gid:
                    ph = gid[c]
                    break
            assert ph is not None, 'no placeholder glyph in the atlas'
            for c in dropped:
                gid[c] = ph
        files['CM/FT%d.TH4' % (i + 1)] = th4
        gids[ch] = gid
    files.update(gfx.patch(zh=True))

    # ---------------------------------------------------------------- EXE
    exe = bytearray(open(os.path.join(SRC, 'SLPS_019.32'), 'rb').read())
    body = bytearray(exe[0x800:])
    # (the old 1323-byte width table at 0x8008444C is no longer read: all six readers point
    #  at WTAB; the area is reused for the page->tpage lookup table below)
    o = 0x80084988 - EXE_BASE
    struct.pack_into('<8H', body, o, *zh_font.clut_ids())
    # The EXE's own width table holds 1323 glyphs (3 pages); with 4+ pages every glyph id
    # >= 1323 read its width from the tables that follow (0, 14, 104 ...) so the sprites
    # came out zero-width or huge.  Move the table to WTAB (pages*441 entries) and point
    # all six readers (lui+addiu pairs) there.
    hi, lo = ((WTAB + 0x8000) >> 16) & 0xFFFF, WTAB & 0xFFFF
    for lui_a, add_a in WTAB_SITES:
        lw_ = struct.unpack_from('<I', body, lui_a - EXE_BASE)[0]
        aw = struct.unpack_from('<I', body, add_a - EXE_BASE)[0]
        assert lw_ >> 26 == 0x0F and (lw_ & 0xFFFF) == 0x8008, hex(lui_a)
        assert aw >> 26 == 9 and (aw & 0xFFFF) == 0x444C, hex(add_a)
        assert ((lw_ >> 16) & 31) == ((aw >> 21) & 31), hex(add_a)
        struct.pack_into('<I', body, lui_a - EXE_BASE, (lw_ & 0xFFFF0000) | hi)
        struct.pack_into('<I', body, add_a - EXE_BASE, (aw & 0xFFFF0000) | lo)
    # grid renderer skips glyph ids >= 0x801 (0x80044A2C: sltiu v0, a1, 0x801): allow glyph
    # ids up to 0xFFE but keep 0xFFF (the "empty cell" marker) skipped like the original did
    g = 0x80044A2C - EXE_BASE
    assert struct.unpack_from('<I', body, g)[0] == 0x2CA20801, hex(struct.unpack_from('<I', body, g)[0])
    struct.pack_into('<I', body, g, 0x2CA20FFF)
    # the runtime code lookup (0x800442A4) scans only the first 1323 table entries
    # (0x80044314: sltiu v0, v0, 0x52b); the extended chapter tables hold up to 2105
    g = 0x80044314 - EXE_BASE
    assert struct.unpack_from('<I', body, g)[0] == 0x2C42052B, hex(struct.unpack_from('<I', body, g)[0])
    struct.pack_into('<I', body, g, 0x2C421000)
    w_words = pages * 64
    tb = zh_font.VRAM_X // 64        # tpage x base of font page 0 (0x0A for VRAM 640, 0x0B for 704)
    if pages == 3:
        # 3-page layout: the original font area 704..896 only.  No tpage relocation, no
        # code cave: the EXE stays byte-identical to the original at these sites.
        assert zh_font.VRAM_X == 704
        for a_, w_ in ((0x800427F8, 0x02202021), (0x800427D8, 0x240202C0),
                       (0x800427E0, 0x240200C0)):
            got_ = struct.unpack_from('<I', body, a_ - EXE_BASE)[0]
            assert got_ == w_, (hex(a_), hex(got_))
    elif pages == 4:
        def putw(a, w):
            struct.pack_into('<I', body, a - EXE_BASE, w)
        # The original renderer looks the tpage value up in a u16 table at 0x80084978
        # (3 entries: 0x0B,0x0C,0x0D) indexed by glyph page (0x80044BB8 / 0x80045220 /
        # 0x800455D0: 'sll v0, page, 1; addu v0, v0, base; lhu v0, (v0)').  Relocate that
        # table into the freed old width-table area (0x8008444C) so it can hold one entry
        # per page and point the three sites at it.  VRAM 896..960 is used by the game's
        # own textures (portraits in the dialogue scenes), so glyph page 3 is stored in
        # image page 4 (make_atlas page_map swap) and mapped to tpage 0x0F (VRAM 960);
        # glyph page 4 falls back to 0x0E (VRAM 896).
        # 4-page layout: 3 pages at 704..896 (the original font area) + 1 page at 576..640
        # (tpage 0x09).  VRAM 896..1024 is the game's own: portraits at 896..960 and the
        # map picture at 960..1024 - a 5-page atlas there replaced the map picture.
        TPAGE_TABLE = 0x8008444C
        tpage_vals = [tb, tb + 1, tb + 2, 0x09]
        o = TPAGE_TABLE - EXE_BASE
        body[o:o + 2 * pages] = struct.pack('<%dH' % pages, *tpage_vals)
        for a in (0x80044BAC, 0x80045100, 0x800455E0):
            w = struct.unpack_from('<I', body, a - EXE_BASE)[0]
            assert (w >> 26) == 9 and (w & 0xFFFF) == 0x4978, hex(a)
            struct.pack_into('<I', body, a - EXE_BASE, (w & 0xFFFF0000) | (TPAGE_TABLE & 0xFFFF))
        # Chapter font loader 0x800425C0 (original):
        #   0x80042738  LoadImage(960, 0, 64, 256) from s0   (1 page: the map picture page)
        #   0x800427D8  LoadImage(704, 0, 192, 256) from s0  (3 pages: the chapter font)
        # The 960 load MUST stay at 960: that page is the map screen picture (the original
        # 960..1024 content is the 32768-byte file loaded by the first load).  Our atlas
        # file is block 0 (3 pages, 192 words wide, 98304 bytes) + block 1 (1 page, 64
        # words wide, at offset 0x18000).  The 704 load reads block 0; a code cave at
        # 0x800427F8 adds a third LoadImage(576, 0, 64, 256) from s0+0x18000 for block 1
        # (glyph page 3 at VRAM 576, tpage 0x09).
        assert struct.unpack_from('<I', body, 0x8004272C - EXE_BASE)[0] == 0x02002821, \
            hex(struct.unpack_from('<I', body, 0x8004272C - EXE_BASE)[0])   # move a1, s0
        assert struct.unpack_from('<I', body, 0x80042738 - EXE_BASE)[0] == 0x240203C0, \
            hex(struct.unpack_from('<I', body, 0x80042738 - EXE_BASE)[0])   # addiu v0, zero, 0x3c0
        CAVE = 0x80084460
        assert struct.unpack_from('<I', body, 0x800427F8 - EXE_BASE)[0] == 0x02202021, \
            hex(struct.unpack_from('<I', body, 0x800427F8 - EXE_BASE)[0])   # move a0, s1
        putw(0x800427F8, 0x0C000000 | ((CAVE >> 2) & 0x03FFFFFF))           # jal CAVE
        cave = [0x27BDFFF0,  # addiu sp, sp, -0x10
                0xAFBF0000,  # sw ra, 0(sp)
                0x24020240,  # addiu v0, zero, 0x240   (x = 576)
                0xA7A20020,  # sh v0, 0x20(sp)
                0x24020040,  # addiu v0, zero, 0x40    (w = 64)
                0xA7A20024,  # sh v0, 0x24(sp)
                0x24020100,  # addiu v0, zero, 0x100   (h = 256)
                0xA7A00022,  # sh zero, 0x22(sp)
                0xA7A20026,  # sh v0, 0x26(sp)
                0x3C010001,  # lui at, 1
                0x34218000,  # ori at, at, 0x8000
                0x02012821,  # addu a1, s0, at          (s0 + 0x18000)
                0x27A40020,  # addiu a0, sp, 0x20
                0x00003021,  # move a2, zero
                0x0C005493,  # jal 0x8001524c          (LoadImage)
                0x00003821,  # move a3, zero
                0x02202021,  # move a0, s1             (the replaced instruction)
                0x3C1F8004,  # lui ra, 0x8004          (return to 0x80042800: skip the
                0x37FF2800,  # ori ra, ra, 0x2800       delay slot we already ran once)
                0x27BD0010,  # addiu sp, sp, 0x10
                0x03E00008,  # jr ra
                0x00000000]  # nop
        o = CAVE - EXE_BASE
        # (the cave sits in the freed old width-table area 0x8008444C..0x80084977, which is
        #  no longer read - the six readers point at WTAB; its bytes are just not zero)
        struct.pack_into('<%dI' % len(cave), body, o, *cave)
        putw(0x800427D8, 0x24020000 | zh_font.VRAM_X)    # 704 (unchanged)
        putw(0x800427E0, 0x24020000 | 192)               # 192 words = block 0
        # NOT patched: 0x80043D80/0x80043D88 (CM.PIC loader 0x80043D44, 192 words at 704).
    code, labels = masm.assemble(MCX_DAY_SRC, base=CODE_BASE, symbols={'STRCAT': STRCAT})
    body = body[:CODE_BASE - EXE_BASE] + code
    img, n = build_strings('SLPS_019.32', bytes(body), EXE_BASE, codes,
                           pool=CODE_BASE + len(code), limit=WTAB)
    resident = {}
    for name in RESIDENT_TEXT:
        for r in load_rows(name):
            t = text_of(r)
            if t is None or 'off' not in r or t in resident:
                continue
            if any(ref[0] == 'code' for ref in r.get('refs', [])):
                continue
            resident[t] = img.alloc(codes.enc(t) + bytes(2))
    body = bytes(img.data)
    assert len(body) <= WTAB - EXE_BASE, hex(len(body))
    wtab2 = bytes(widths) + bytes([12]) * (pages * zh_font.PER_PAGE - len(widths))
    body += bytes(WTAB - EXE_BASE - len(body)) + wtab2
    body += bytes((-len(body)) % 0x800)
    hdr = bytearray(exe[:0x800])
    struct.pack_into('<I', hdr, 0x1C, len(body))
    files['SLPS_019.32'] = bytes(hdr) + body
    print('EXE', hex(len(body)), 'code', len(code), 'strings', n, 'end', hex(EXE_BASE + len(body)))

    # ---------------------------------------------------------------- overlays
    for name in OVERLAYS:
        data = open(os.path.join(SRC, name), 'rb').read()
        probe = (OVL + len(data) + 0xF) & ~0xF
        failed = len(FAILED)
        img, n = build_strings(name, data, OVL, codes, pool=probe, limit=OVL_LIMIT, resident=resident)
        used = img.pool - probe
        if len(img.data) > len(data):
            del FAILED[failed:]
            top = (OVL_TOP - used) & ~0xF
            assert top >= OVL + len(data), (name, hex(top))
            img, n = build_strings(name, data, OVL, codes, pool=top, limit=OVL_TOP, resident=resident)
            assert OVL + len(img.data) <= OVL_TOP
        if name == 'DC/OPN.BIN':
            # The prologue overlay loads the chapter-0 atlas itself: original
            # LoadImage(704, 0, 192, 256) from 0x80138000 (block 0).  The code cave that
            # added block 1 (page 3 at 576) made "New Game" black-screen, so it is
            # disabled for now: only the original load runs.
            assert struct.unpack_from('<I', img.data, 0x800CFBF4 - OVL)[0] == 0x240202C0
            assert struct.unpack_from('<I', img.data, 0x800CFBFC - OVL)[0] == 0x240200C0
        if name == 'DC/MCX.BIN':
            for a, b in mcx_code(codes, labels):
                img.data[a - OVL:a - OVL + len(b)] = b
                n += 1
        if n:
            files[name] = bytes(img.data)
            print(name, 'strings', n, 'size', hex(len(data)), '->', hex(len(img.data)))

    # ---------------------------------------------------------------- STC
    for name in STCS:
        orig = open(os.path.join(SRC, name), 'rb').read()
        rows = load_rows(name)
        n_str = struct.unpack_from('<I', orig, struct.unpack_from('<I', orig, 8)[0])[0] // 8
        strings = [None] * n_str
        names, jobs = {}, {}
        for r in rows:
            t = text_of(r)
            if 'stc' in r:
                strings[r['stc']] = t
            elif 'name' in r:
                names[r['name']] = t
            elif 'job' in r:
                jobs[r['job']] = t
        if None in strings:
            print(name, 'untranslated strings:', strings.count(None))
            strings = [t if t is not None else '' for t in strings]
        nrec = struct.unpack_from('<I', orig, 0x0C)[0]
        for i in range(nrec):
            names.setdefault(i, '')
            jobs.setdefault(i, '')
        ch = os.path.basename(name)[:2]
        glyph_of = gids[ch]
        sqc_name = name.replace('.STC', '.SQC')
        sqc = open(os.path.join(SRC, sqc_name), 'rb').read()
        n0 = len(strings)
        nvar = 0
        shared_v = {}
        allv = [(r, v) for r in rows for v in (r.get('zh_variants') or [])
                if 'stc' in r and v.get('zh') is not None]
        allv.sort(key=lambda rv: 'ref' not in rv[1])
        for r, v in allv:
            if v['zh'] not in shared_v:
                strings.append(v['zh'])
                shared_v[v['zh']] = len(strings) - 1
            if 'ref' in v:
                sqc = talk.patch_run(sqc, int(v['ref']), r['stc'], shared_v[v['zh']], n0, single=True)
            else:
                sqc = talk.patch_run(sqc, int(v['msg']), r['stc'], shared_v[v['zh']], n0)
            nvar += 1
        if nvar:
            files[sqc_name] = sqc
            print(sqc_name, 'variants', nvar)
        data, P, ntab, term = build_stc(orig, codes, strings, [names[i] for i in range(nrec)],
                                        [jobs[i] for i in range(nrec)], glyph_of, extra=list(glyph_of))
        verify_stc(data, codes, strings)
        files[name] = data
        print(name, hex(len(orig)), '->', hex(len(data)), 'P', P, 'table', ntab)
    for f in FAILED:
        print('NOT INSERTED (needs <= %d bytes, has %d): %s %r' % (f[3], f[2], f[0], f[1]))

    # ---------------------------------------------------------------- disc
    stem = 'Vampir (Chinese v%s)' % version
    t1 = os.path.join(out_dir, stem + ' (Track 1).bin')
    disc = Disc.open_copy(TRACK1, t1)
    before = disc.nsectors
    reserve = [('SLPS_019.32', 0xBC000)] + [(n, 0x23000) for n in OVERLAYS] + [(n, 0x34000) for n in STCS]
    for name, cap in reserve:
        data = files.pop(name, None)
        if data is None:
            data = disc.read_file(name)
        disc.replace(name, data, reserve=cap // 2048)
    for name, data in files.items():
        moved = disc.replace(name, data)
        if moved:
            print('moved', name)
    grow = disc.nsectors - before
    if grow:
        e = disc.entries['DUMMY.DA']
        e.lba += grow
        disc._write_dir_record(e)
    disc.close()
    t2 = os.path.join(out_dir, stem + ' (Track 2).bin')
    if not os.path.exists(t2) or os.path.getsize(t2) != os.path.getsize(TRACK2):
        shutil.copyfile(TRACK2, t2)
    cue = ('FILE "%s (Track 1).bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
           'FILE "%s (Track 2).bin" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n'
           % (stem, stem))
    open(os.path.join(out_dir, stem + '.cue'), 'w').write(cue)
    print('disc grew by', grow, 'sectors ->', os.path.join(out_dir, stem + '.cue'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', default='0.1.0-zh')
    ap.add_argument('--pages', type=int, default=3)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    build(a.version, a.pages, a.out)


if __name__ == '__main__':
    main()
