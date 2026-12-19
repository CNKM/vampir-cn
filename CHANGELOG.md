# Change log

## 0.1.26-zh - default names 克里斯托弗 / 杜兰 (2026-12-19)

- Default player names OPN.BIN@13A8 / 13B8: Chris -> 克里斯托弗 (5 chars,
  the 6-char branch), Duran -> 杜兰 (the 4-char branch).  The name-entry grid
  stays the Latin A-Z/a-z/0-9 grid + OK (a Chinese 88-character grid was
  built and tried, then reverted at the user's request: name input stays
  English); the prompt stays 「请给出名字。」.
- build_zh.py: NAME_GRID / LETTER_ROWS characters only enter the Shift-JIS
  fullwidth prefix when they have a Shift-JIS code (cp932); CJK characters in
  those rows keep their normal 0xE0xx codes.  Atlases hold 1319/1319/1319
  glyphs (prefix 116 + rest 1203), 4 slots spare per chapter.
- SLPS_019.32@6A0 (直系がいません / "No direct servants."): zh 没有直系 ->
  没有直系手下 (6 chars <= 7).

## 0.1.25-zh - blood-suck numbers shown again: the "０" digit template is kept (2026-12-19)

- M0B.BIN@32C / M2B.BIN@32C is not display text but the digit template of the
  blood-suck page: eight code sites (0x800E5E2C, 0x800E5F9C, 0x800E6108 ...)
  copy its three bytes (82 4F 00) to the stack and overwrite the low byte with
  0x4F + digit to build the ０-９ strings of the stat numbers.  The zh row had
  been left empty (zh "", zh_done true), so the built overlay held 00 00 and
  every number on that page came out blank.  zh is back to 「０」 (SJIS 0x824F);
  the overlay keeps 82 4F 00 (rows M0_C_M0B.BIN.json / M2_C_M2B.BIN.json).

## 0.1.24-zh - menu labels redrawn with Fusion Pixel bitmap glyphs (2026-12-19)

- CM/CM.TH4 Chinese labels (tools/gfx.py) are now drawn with the Fusion Pixel
  monospaced zh_hans BDF bitmaps (1-bit, no antialiasing) instead of the
  antialiased simhei text that looked blurry in-game.  gfx.py: bdf_glyphs() and
  cjk_mask() load work/fonts/fusion{8,10}-bdf (the 12 px BDF was already used for
  the chapter atlas) and pick the largest size that fits the label's inner box:
  10 px for 66 labels, 8 px for the 16 labels whose inner box is only 7-8 px
  high (攻击能力/吸血能力/临界体力/通常体力/体力/诺斯费拉图/副标题 ...).
  text_alpha_cjk(simhei) stays as the fallback.

## 0.1.23-zh - Chinese menu labels (CM.TH4) + Blood Flow renamed 血量 (2026-12-19)

- Menu labels baked into CM/CM.TH4 are now Chinese: work/ui/cm_labels.json carries a
  `zh` field for 82 of its 83 labels (PAUSE menu, Options page, status screen, battle
  command bar, Victory/Defeat, Nosferatu/Dhampir, the in-game logo subtitle
  「吸血鬼传说 汉化版」); the Vampir logo itself stays as in the original.  tools/gfx.py:
  cm_patch(data, zh=False) draws the `zh` text with simhei through the new
  text_alpha_cjk() helper (shrinks until width AND height fit), and patch(zh=True)
  passes zh through.
- 「血流量」 renamed to 「血量」 everywhere (tutorial rows M0#2532..2725, the 使用血量
  labels in M0B/M1B/M2B.BIN, the status label in CM.TH4); the message
  SLPS_019.32@5FC (jp 吸血に必要な血流量が無い) now reads 「血量不足，无法吸血」.

## 0.1.22-zh - fluency review + Chinese staff-credit roles (2026-12-19)

- Fluency review (5 background tasks: M0 / M1 / M2-A / M2-B / M2-C): M0 23, M1 ~90,
  M2 68+136+101 lines reworded (work/review/M2_*.json merged into the rows).
- The 7 lines that exceeded the 20-fullwidth-character row limit by one character
  are fixed, so len(zh) <= len(jp) holds for every row; 阿丽莎 -> 阿莉莎;
  M2#3891 -> 「呢？」 with M2#3890 adjusted to 「老爷爷，您在这里做什么」.
- After the review 4 (M1) + 4 (M2) glyphs fell below the frequency cut and got
  trimmed; those lines were rewritten instead, so all three chapters are back at
  1323/1323 glyphs with 0 trimmed.
- DC/ST.DAT staff-credit role titles are now Chinese (zh_lines, simhei 11px);
  the staff-name TIM 0x8060 and the Anchor Inc. logo stay as in the original; the
  credits burned into the OP.STR/AD.STR movie are video and left untouched.

## 0.1.21-zh - option B: rewrite the text instead of trimming glyphs (2026-12-19)

- The 3-page atlas (1323 glyphs per chapter) now holds every glyph the game uses:
  the Chinese text was rewritten (word-level synonyms) to avoid the rarest glyphs
  instead of drawing them as a placeholder.  Trimmed glyphs: M0 265 -> 0, M1 573 -> 0,
  M2 783 -> 0.  Atlas usage: M0 1322, M1 1323, M2 1323 of 1323.
- The name-entry prompt is 「请给出名字。」 (GRID_MESSAGE) and the OP/ED name rows
  were adjusted so they fit the same glyph set.
- Scripts used for the rewrites: work/rewrite_m0_pass1..6.py, work/rewrite_m1_pass1..7.py,
  work/rewrite_m2_pass1..5.py (word-level replacements only, so sentences stay readable).
- Known rough edges: a few rewritten lines read a little stiff; 7 lines still exceed
  the 20-fullwidth-character row limit by one character.

## 0.1.20-zh - memory-card UI glyphs survive trimming; □ placeholder (2026-12-19)

- Text found in DC/MCX.BIN and SLPS_019.32 (memory-card / system messages) is weighted
  x50 when the atlas picks glyphs, so 槽 / 勿 / 拔 are kept and no longer trimmed away.
- □ is added to the fixed prefix (ASCII + fullwidth punctuation) and is now the glyph
  drawn for a trimmed character (was ?).

## 0.1.19-zh - Chinese subtitles for the opening CG (2026-12-19)

- 22 subtitle strips of the opening movie (DC/DOP.DAT 8, DD3 5, DED 5, LDN 4) carry a
  Chinese line (simhei, size 15) in work/ui/gfx_text.json; gfx.patch(zh=True) draws it.

## 0.1.18-zh - Chinese title subtitle (2026-12-19)

- The title logo "Vampir" stays untouched; the subtitle "Legend of the Vampire" is
  replaced by 「吸血鬼传说 汉化版」 (DC/OPN.DAT subtitle entry, zh field).

## 0.1.17-zh - gfx text patcher learns Chinese (2026-12-19)

- tools/gfx.py: patch(..., zh=False); a work/ui/gfx_text.json entry may carry
  zh / zh_font / zh_size / zh_dy and the Chinese string is rendered instead of the
  English one.  build_zh.py calls gfx.patch(zh=True).

## 0.1.16-zh - back to a 3-page atlas at 704..896 (2026-12-19)

- 576..640 is overwritten by the game's own textures in dialogue scenes, so the
  4-page split is dropped: the atlas is again 3 pages at VRAM 704..896 (192 words
  wide, 98304 bytes each), 1323 glyphs per chapter.
- pages == 3 keeps the original tpage values and needs no code cave: the loader
  instructions 0x800427D8 (x=704), 0x800427E0 (w=192) and 0x800427F8 are asserted to
  be the originals; only 0x80044314 / 0x80044A2C and the width table stay patched.
- Glyphs are still picked by usage frequency; the rarest ones are trimmed and drawn
  with the placeholder: M0 265, M1 573, M2 783 (fixed in 0.1.21 by rewriting).

## 0.1.15-zh - glyphs sorted by usage frequency (2026-12-19)

- VRAM 576..640 turned out to be overwritten by the game in dialogue scenes, so the
  glyph list is now ordered by frequency (most used glyphs go to the always-safe pages
  0..2, the rarest to the page that gets overwritten).

## 0.1.14-zh - delay-slot fix for the 576 LoadImage cave (2026-12-19)

- The cave at 0x80084460 ended with `jal`/delay slot executed twice (`addiu s1,s1,1`),
  so the load was skipped; the cave now returns to 0x80042800 (`lui ra,0x8004;
  ori ra,ra,0x2800`).  576 then loaded correctly - and was overwritten by the game's
  own textures right after, which ruled the area out.

## 0.1.13-zh - original 960 map load restored, extra LoadImage(576) cave (2026-12-19)

- Restores the original 960 (map picture) font load and hooks 0x800427F8 with
  `jal 0x80084460`: the cave issues an extra LoadImage(576, 0, 64, 256) from
  s0+0x18000 (block 1 of the 4-page atlas).  Map screen is back; text broke again
  because of the delay-slot bug fixed in 0.1.14.

## 0.1.12-zh - prologue overlay loader tweak (2026-12-19)

- Intermediate OPN.BIN (prologue overlay) loader tweak; EXE unchanged.  Superseded
  by 0.1.13.

## 0.1.11-zh - prologue overlay loader tweak (2026-12-19)

- Intermediate OPN.BIN (prologue overlay) loader tweak plus regenerated M1/M2 glyph
  tables; EXE unchanged.  Superseded by 0.1.13.

## 0.1.10-zh - 4-page split atlas: 704..896 + 576..640 (2026-12-19)

- The map screen picture lives at VRAM 960..1024 (the 5-page atlas put glyph page 3
  there and replaced it).  VRAM 896..1024 is the game's own (portraits at 896..960,
  map picture at 960..1024), so the atlas is now 4 pages: 3 pages at 704..896 (the
  original font area) + 1 page at 576..640 (free in the dialogue and map screens).
- zh_font.make_atlas_blocks(chars, blocks=(3, 1)): block 0 = pages 0..2 (192 words wide,
  98304 bytes), block 1 = page 3 (64 words wide, 32768 bytes).
- EXE chapter font loader 0x800425C0: the 704 load keeps the original 192-word width
  (block 0); the 960 load (0x80042738) is repointed to x=576 with its source shifted to
  s0+0x18000 (code cave at 0x80084460); tpage table = [0x0B, 0x0C, 0x0D, 0x09].
- OPN prologue overlay: block 0 loads as before; a code cave (0x800E7DE0) adds
  LoadImage(576, 0, 64, 256) from 0x80150000 for block 1.
- Capacity 1764 glyphs: M0 (1587) unchanged; M1 trims its 131 rarest glyphs and M2 its
  341 rarest (drawn with a placeholder) - the trade-off accepted for the map picture.

## 0.1.9-zh - map background restored (CM.PIC loader patch removed) (2026-12-19)

- Fix: 0x80043D80/0x80043D88 was treated as a second font-atlas loader, but 0x80043D44
  reads file 0x7c (CM/CM.PIC) and loads 192 words x 256 rows at VRAM 704..896 - the map
  screen background.  Since 0.1.4 the width was widened to pages*64 words (320), so the
  game loaded a wrong slice of the picture and wiped VRAM 896..1024 (where the map
  background / portraits live).  Both instructions are back to the original values.
  (The real atlas loader is 0x800427D8/0x800427E0 and the OPN overlay loader 0x800CFBF4/
  0x800CFBFC; those stay patched.)

## 0.1.8-zh - grid renderer empty-cell limit (2026-12-19)

- Fix: 0x80044A2C (sltiu v0, a1, limit) was raised to 0x1000 in 0.1.4, which also let the
  grid renderer draw the 0xFFF "empty cell" marker as a glyph.  Limit is 0xFFF now: glyph
  ids up to 2204 pass, 0xFFF stays skipped.

## 0.1.7-zh - glyph page 3 moved to VRAM 960, tpage lookup table (2026-12-19)

- Root cause of the remaining garbles in the chapter 1 dialogue: the 5-page atlas at
  VRAM 704..1024 put glyph page 3 at 896..960, and the game loads its own textures there
  (portraits in the dialogue scenes) - 373 glyphs of page 3 were overwritten.
- The original renderer looks the tpage value up in a u16 table at 0x80084978 (3 entries:
  0x0B,0x0C,0x0D) indexed by glyph page; the 0.1.4-0.1.6 patch replaced that lookup with
  'addiu v0, page, tb'.  The table is relocated into the freed old width-table area
  (0x8008444C) with one entry per page [0x0B,0x0C,0x0D,0x0F,0x0E] and the three sites
  (0x80044BAC / 0x80045100 / 0x800455E0) point at it again.
- make_atlas() takes a page_map: the 5-page atlas image swaps image pages 3 and 4, so glyph
  page 3 lands at VRAM 960 (tpage 0x0F) and glyph page 4 (the rarest 441 glyphs) falls back
  to 896 (tpage 0x0E, overwritten by the game's own textures).
- Verified in the emulator: boot 0 mismatched glyphs; opening subtitle 93 mismatches, all
  in page 4 (gid >= 1775); chapter 1 dialogue 290 mismatches, all gid >= 1764.  M0 uses
  1587 glyphs (pages 0-3), so its text is fully intact; the chapter 1 dialogue and the
  opening subtitle show no garbled characters.

## 0.1.6-zh - atlas back at VRAM 704, 5 pages (2026-12-19)

- Root cause of the vertical-stripe garbles: the 6-page atlas at VRAM 640 was overwritten
  by the game's own textures (VRAM 640..672, 33 words wide; the corrupt bytes match data in
  DC/COP.DAT, DC/CP1.DAT, DC/DD3.DAT, DC/DED.DAT).  The atlas moved back to the original
  VRAM 704 (tpage base 0x0B) and uses 5 pages (2205 glyphs: M0 1587 / M1 1895 / M2 2105).
- Verified: 0 mismatched glyphs at boot and at the opening subtitle; the subtitle frame is
  clean ("喂，你觉得死到底是怎么回事？").

## 0.1.5-zh - extended chapter code tables (2026-12-19)

- The runtime encoder (0x800442A4) scans only the first 1323 entries of the chapter table
  (0x80044314: sltiu v0, v0, 0x52b); raised to 0x1000.
- build_stc(extra=...) appends every character of the chapter's atlas to the code table, so
  overlay text (OPN/MCX/END, chapter overlays) that shares the table can use any glyph.

## 0.1.4-zh - CLUT offset, width table relocation (2026-12-19)

- Fix: the 4bpp atlas CLUT rows were written at the wrong offset (the CLUT x is a VRAM word
  column, so the byte offset is y*(tex_w//2) + (x-VRAM_X)*2); the text attributes had no
  palette before.
- Fix: the glyph width table (one byte per glyph) was 1323 bytes long; it is relocated to
  0x800CA000 (WTAB) and sized pages*441, the six readers (0x80044518 / 0x80044C50 /
  0x80045020 / 0x80045364 / 0x80045708 / 0x80045EBC) are repointed and the grid renderer's
  glyph limit (0x80044A2C) raised.

## 0.1.3-zh - complete Chinese script, 22119/22119 rows (2026-12-19)

- Translation finished: all 285 slices / 22119 rows applied (`tools/zh_slices.py apply`),
  covering the M0/M1/M2 chapters, the prologue/epilogue overlays, menus and shared UI.
  zh_check: 0 missing / 0 marker mismatches; 7 rows stay 1 character over (the documented
  short-fragment exceptions such as `様` -> `大人` recorded in the chapter reports).
- Rebuilt with the full script: glyphs M0 1587 / M1 1895 / M2 2105 in the 6-page atlas
  (capacity 2646, VRAM 640, ASCII prefix 113).
- STC tables: M0 0xd9d1 -> 0xb3ad, M1 0x2069f -> 0x1ab61, M2 0x337da -> 0x2a59a;
  SQC variants M0 4 / M1 3 / M2 76. Disc grew by 2026 sectors.
- Output: `work/output/0.1.3-zh/Vampir (Chinese v0.1.3-zh).bin/.cue`.

## 0.1.1-zh - tpage patch fix, 6-page atlas at VRAM 640 (2026-12-18)

- Fix: the single-line text renderer's tpage patch (0x800455D0) overwrote v1, which still held
  the DR_TPAGE sprite counter for the 'sll a1, v1, 3' two instructions later. Every DR_TPAGE
  prim went to a slot chosen by the font page instead of the running counter. DC/MCX.BIN (the
  load/save menu) calls that renderer 35 times - this is the likely cause of the black screen
  after choosing LOAD GAME. The patch now puts the tpage value in v0 and moves it to v1 only
  after the counter has been used.
- Fix: the prologue overlay DC/OPN.BIN loads the font atlas itself (LoadImage x 0x800CFBF4,
  width 0x800CFBFC). Both are patched now (before, only the two EXE loaders were, so the
  prologue loaded 3 of the 5 pages).
- Glyph capacity: the atlas base moved from VRAM 704 to 640 (tpage base 0x0A) and uses 6 pages
  (2646 glyphs). At 11417/22119 rows translated M1 needed 2162 and M2 2280 glyphs (limit was
  2205). The ASCII prefix is trimmed to the characters actually used (108 instead of 164
  glyphs per chapter).
- Rebuilt with all translations applied so far (11417 rows).
