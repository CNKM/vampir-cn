# Vampir: Kyuuketsuki Densetsu 简体中文汉化

PlayStation 游戏《Vampir: Kyuuketsuki Densetsu》（ヴァンピール ～吸血鬼伝説～，Artdink 1999，SLPS-01932）的简体中文汉化工程。

本仓库只包含 **中文译文、字库与构建脚本**，不包含游戏本体数据。请用你自己的日文原版光盘（BIN/CUE）生成汉化盘。

## 你需要什么

- 自己的日文原盘 dump（Redump "Vampire - Kyuuketsuki Densetsu (Japan)"），BIN/CUE，每轨一个文件：

| 文件 | SHA-256 |
| --- | --- |
| `Vampire - Kyuuketsuki Densetsu (Japan) (Track 1).bin` | `0151a010f34684334d6398f81d7438ca73d397421e1eb1d0df57d11820c6e6a9` |
| `Vampire - Kyuuketsuki Densetsu (Japan) (Track 2).bin` | `97b2e9112d03db59fca943cf74e21eddbd507636e41bfa0d03d92ed4182187e6` |

- Python 3.10+ 以及 `pillow`、`numpy`：`pip install pillow numpy`

## 生成汉化盘

1. 把两个 `.bin` 放到 `dist/` 目录（文件名与上表一致）。
2. 解出原盘文件：
   `python tools/extract_iso.py "dist/Vampire - Kyuuketsuki Densetsu (Japan) (Track 1).bin" work/source/disc`
3. 构建：

   ```
   python tools/build_zh.py --version 0.1.25-zh --pages 3
   ```

4. 产物在 `work/output/0.1.25-zh/`：`Vampir (Chinese v0.1.25-zh).cue` + Track 1 / Track 2 `.bin`。用模拟器打开 `.cue` 即可。

构建只改 **Track 1**（会变大）；Track 2 与 `.cue` 原样复制，原始文件保留不动。

> 即时存档与构建版本绑定：换版本后旧的即时存档不要用；记忆卡存档可以继续用。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| `work/translation/zh/rows/*.json` | 中文译文行（22,119 行，含行 id、偏移/长度/引用与 `zh` 文本） |
| `work/glossary/glossary_zh.json` | 术语表（人名 / 地名 / 术语） |
| `work/ui/cm_labels.json`、`gfx_text.json`、`cm_buttons.json` | 菜单与图内文字的标签、坐标数据 |
| `work/fonts/fusion{8,10,12}-bdf/` | Fusion Pixel 点阵字体（OFL 1.1，见各目录 `OFL.txt`） |
| `tools/` | 构建脚本（`build_zh.py`、`extract_iso.py`、`zh_check.py` 等） |
| `docs/TEXT_SYSTEM.md` | 游戏文本系统 / 文件格式笔记（技术参考） |
| `docs/TRANSLATING_ZH.md` | 中译规范（长度限制、术语、占位符） |
| `CHANGELOG.md` | 版本记录 |

## 说明

- 译文保留 `{...}`、`▼`、`[...]`、`/` 等控制符；每行长度不超过日文原文（全角 12px，一行 ≤20 全角字）。
- 字库：每章 1323 个字形（3 页，VRAM 704..896），游戏内用 Fusion Pixel 点阵（8/10/12px）。
- `tools/zh_check.py` 可检查译文的长度与占位符约束。
- 不包含游戏数据；`Vampir: Kyuuketsuki Densetsu` © 1999 Artdink。
- 构建工具基于 retro-trans/Vampir 的 MIT 许可工具链；字体 Fusion Pixel（OFL 1.1）。
  译文与汉化脚本以 MIT 许可发布（见 `LICENSE`）。
