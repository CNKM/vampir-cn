# 中译说明（Translating to Chinese）

> 注：文中提到的 `slices/`、`done/`、`assign/`、`reports/` 与 `glossary.json` 是翻译阶段的临时文件，不随仓库发布；仓库只保留 `rows/`（成品译文）与 `glossary_zh.json`。


目标：把 `work/translation/zh/rows/*.json` 里 22,119 行游戏文本全部译成简体中文（底本 = 日文原文 `jp` + 英文全译 `en` 对照）。
成品会用 12×12 点阵中文字库渲染（每个全角字 12px 宽，与日文原版相同）。

## 目录与文件

| 路径 | 说明 |
| --- | --- |
| `work/translation/zh/rows/<file>.json` | 行数据（源：`work/translation/en/rows/` 的拷贝，含 `id, jp, en`，STC 还有 `stc/name/job` 等） |
| `work/translation/zh/slices/<slice>.json` | 切片：`rows` 为待译行（`id, jp, en, used_in?, en_variants?, en_note?`），`before`/`after` 为前后各 10 行上下文（只有 `id, jp`） |
| `work/translation/zh/done/<slice>.json` | **你的产出**（见下） |
| `work/translation/zh/assign/*.txt` | 每个后台任务的切片清单（一行一个 slice 名） |
| `work/translation/zh/reports/*.md` | 每个后台任务的进度报告 |
| `work/glossary/glossary_zh.json` | 中文标准译名：主角 13、地名 8、术语 48、村民 208（含 `chapter,index,jp,en,zh,job_jp`） |
| `work/glossary/glossary.json` | 术语背景说明（英文） |

## 产出格式（done/<slice>.json）

UTF-8 JSON 数组，**覆盖切片 rows 的全部 id**（一行不漏，顺序不限）：

```json
[
  {"id": "M0#7", "zh": "啊，"},
  {"id": "M0#8", "zh": "是你啊！", "note": "需要时写简短备注"},
  {"id": "M0#12", "zh": "欢迎", "variants": [{"msg": 1403, "zh": "欢迎回来"}]}
]
```

- `zh`：译文（可以写空串 `""`，表示原文此处故意留空）。
- `variants`：仅当同一片段在不同句子（`used_in` 里的 `msg`）必须译得不一样时用；`msg` 取自 `used_in[].msg`。
- `note`：可选的简短说明（不进入游戏）。
- 写完一个切片立刻存盘；可以用 `python tools/zh_slices.py apply` 把 done 合进 `rows`，`python tools/zh_slices.py status` 看进度。
- 自检：`python tools/zh_check.py`（缺行、超长、非法字符；也可只查自己负责的切片）。

## 硬约束（违反会溢出 / 花屏 / 死机）

1. **字宽**：每个汉字/全角字符占 12px 一格。对话窗口一行最多 **20 个全角字**、最多 3 行（≤60 字）；其它窗口按原文的 `/` 换行位置为准。
2. **控制记号原样保留**：`/`（换行）、`▼`（等待按键）、`{PLAYER_NAME}`、`{PARTNER_NAME}`、`[PLAYER]`、`[XXX]`（说话人标记）等；不要翻译、不要删除、不要改全角/半角。
3. **长度**：一行译文按全角字数计，原则上 **≤ 对应日文原文**（两者同宽）。放不下就压缩措辞，不要删信息；确实要断句时才在合适处插 `/`（整段仍不能超过原文总字数）。
4. **STC 片段**（id 形如 `M0#123`）：多个片段运行时会拼成一句（见 `used_in[].text`，`«#7 あっ、»` 是片段占位）。片段之间**不要加空格**，要能自然衔接；片段译文不要自带多余的句末标点（除非原文有）。
5. **译名**：人物、地名、术语、村民名严格用 `glossary_zh.json`：
   - Vampir=血族（族人对自己的称呼），vampire=吸血鬼，Nosferatu=诺斯费拉图，Dhampir=丹皮尔，servant/配下=手下，familiar/使い魔=使魔，Critical Vitality=临界体力，Blood Flow=血流量，N/D Progress=N/D 转化度，Affinity=亲密度，Strength=力量，Intellect=智力，Charm=魅力，Morality=道德，holly=冬青，garlic=大蒜，altar=祭坛，blessed sword=圣剑，holy water=圣水，blessed mirror=圣镜，holy stake=圣桩，coffin=棺材，coffin raid=撬棺，Domination Map=支配图，rumor=传闻
   - 主角：Christopher=克里斯托弗（昵称 Chris=克里斯），Duran=杜兰，Ragash=拉加什，Rusalie=露莎莉，Sistina=希斯蒂娜，Orgo=奥尔戈，Rose=罗丝，Count Valaur=瓦拉乌尔伯爵，Jonathan Harker=乔纳森·哈克，Jack Seward=杰克·苏厄德，Arthur Holmwood=亚瑟·霍姆伍德，Quincey Morris=昆西·莫里斯，Van Helsing=范·海辛
   - 地名：Medoekia=梅多基亚，Calstatt=卡尔施塔特，London=伦敦，Eisen=艾森，Rakova=拉科瓦，Piccadilly=皮卡迪利，the University of Amsterdam=阿姆斯特丹大学，the British Empire=大英帝国
   - 村民名/职业行（`M0/name0`、`M1/job3` 等）：照 `glossary_zh.json` 的 `villagers` 表（按 `chapter`+`index`）；职业译成简短中文（如 畑番→看守田地、木くつ作り→木鞋匠、パン屋「ベッケル」主人→面包店「贝克尔」店主）。
6. **标点**：中文全角标点 `，。！？：；…—「」『』・`；数字、拉丁字母保持半角；`♪`、`×` 等符号原样。
7. **以 `jp` 为准**，`en` 作为理解参考；两者冲突或 `jp` 有歧义时用 `en` 帮助判断，拿不准就记在 `note`。
8. **不要**把译者注、拼音、英文原文写进 `zh` 正文。

## 质量要求

- 通顺自然的简体中文；对白符合人物身份、年龄、性别和语气（村民、贵族、猎人、吸血鬼各有口吻）。
- 保留原文的省略、口癖、语气词、敬称（様→「大人/先生/小姐」看语境；「お前」→「你」等）。
- 专有名词统一；同一句话在上下文中前后一致（可参考 `before`/`after`）。
- 不确定的地方不要卡住：按最佳判断翻译并在 `note` 记一句。

## 后台任务工作方式（每轮）

1. 读自己的 `assign/<任务>.txt`，列出其中尚未在 `done/` 出现的切片（按清单顺序）。
2. 每轮处理最前面 1–3 个切片（量力而行，别把上下文撑爆）：
   - 读 `slices/<slice>.json`（必要时读前后切片上下文、`glossary_zh.json`）；
   - 翻译 → 写 `done/<slice>.json`（写前确认行数 = 切片 rows 数、JSON 合法）；
   - 每写完一个切片马上存盘。
3. 可运行 `python tools/zh_check.py <slice> ...` 自查（或 `python tools/zh_slices.py apply` 后再查）。
4. 更新 `reports/<任务>.md`：已完成切片数 / 剩余切片数 / 疑点。
5. 调 `background_task checkpoint`：
   - 还有剩余切片：`continue=true`，`next_run_at` = 现在 + 10 秒（连续执行，不等间隔）；
   - 清单全部完成：`continue=false`（并写清报告）。
