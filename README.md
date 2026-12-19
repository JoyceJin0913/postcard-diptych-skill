# 旅行影像 · 双明信片与实景彩墨

本仓库提供五个可以单独安装的 Codex Skill。

| 想做的图 | 使用的 Skill |
| --- | --- |
| 实拍主角配自定义心想气泡、跨边手写标题和波浪短诗 | [`$daydream-journal`](skills/daydream-journal/SKILL.md) |
| 用黑白主照、当地语言短诗、局部留色和叠片做旅行双卡 | [`$photo-poetry-diptych`](skills/photo-poetry-diptych/SKILL.md) |
| 一张照片里，真实人物或主景向四周延伸成写意彩墨 | [`$photo-ink-wash`](skills/photo-ink-wash/SKILL.md) |
| 上下两张明信片，搭配拍立得、文字与独立画稿 | [`$postcard-diptych`](skills/postcard-diptych/SKILL.md) |
| 上卡有城市图形，下卡三张实拍交界处有抠图，底图虚化 | [`$city-postcard-diptych`](skills/city-postcard-diptych/SKILL.md) |

## 幻想手记 · Daydream Journal

上卡让主角的心事浮进云朵气泡，下卡用波浪短句、小横照和一段诗接住这个念头。外底、纸面和字色由整组照片共同决定，包括没有排进画面的原片。气泡可以放一句原话、一幅透明插画，或一枚自带云框的完整贴图。

在仓库根目录可单独安装。排版工具使用 Python 3.9+ 与 Pillow。把愿望画成插图时，另用所在环境的图像生成工具。

```bash
mkdir -p ~/.codex/skills
cp -Rn skills/daydream-journal ~/.codex/skills/
```

在新对话里附上照片，试试这两句。

```text
用 $daydream-journal 把这组照片做成幻想手记。主角想自由自在地当个少爷，气泡里用像素小插画表现。
只把气泡换成「今天去看海」，其他画面和诗句保持不变。
```

[排版与更换气泡](skills/daydream-journal/references/rendering.md)介绍整组取色、气泡方向、换字和分层导出。[示例配置](skills/daydream-journal/assets/layout.example.json)可以复制到自己的照片项目里。

## 摄影诗集 · Photo Poetry Diptych

把两张 4:3 横卡排进 3:4 竖幅。上卡让彩色小照、短诗和黑白主照彼此呼应，下卡把两张小照错位叠在局部留色的大图上。整组旅行照共同决定配色。主诗可以使用当地语言，其他文字可以独立保留或替换。

在仓库根目录运行以下命令可单独安装。随附排版脚本使用 Python 3.9+ 与 Pillow。

```bash
mkdir -p ~/.codex/skills
cp -Rn skills/photo-poetry-diptych ~/.codex/skills/
```

在新对话里附上旅行照，输入

```text
用 $photo-poetry-diptych 把这组旅行照做成摄影诗集双明信片。按整组取色，主诗用当地语言，其他小字保留英文。
```

[排版与复现指南](skills/photo-poetry-diptych/references/rendering.md)介绍整组取色、蒙版、字体、局部换字和分层导出。文案及语种由使用技能的 Agent 结合照片和用户要求决定。

## 城市剪影 · City Postcard Diptych

用整组旅行照决定外框、纸色与强调色。上卡左侧保留实拍，右侧从整组照片提炼一两个代表性元素。例如把俯拍海湾的弧线和人像背后的落日画成浪花与圆日。默认使用纯图形，若加入另一张照片，位置随轮廓和留白决定，无需居中。

下卡用独立照片做虚化背景，三张清晰小图呈左一右二排列，透明抠图压在三图交界处。标准版用六张不同的照片，另配一幅独立画稿。裁切、虚化和抠图都占用各自的原片。

在仓库根目录可单独安装，不依赖其他技能。安装前请确认目标目录没有同名技能。

```bash
mkdir -p ~/.codex/skills
cp -R skills/city-postcard-diptych ~/.codex/skills/
```

在新对话里附上原片，输入

```text
用 $city-postcard-diptych 把这组旅行照做成一对城市明信片，按照片的光线和环境选色，每张原片只用一次。
```

[合成指南](skills/city-postcard-diptych/references/rendering.md)提供独立脚本的取色、检查与导出方法。画稿和透明抠图需先备好，脚本不生成新的城市风景。

## 实景彩墨 · Photo Ink Wash

“神庙同款”从照片里选一两处自然的接笔位置。例如，檐线沿原来的透视延伸成飞白，真实船桨的末端化作一笔浓墨，落在淡青水纹上。默认使用彩墨洇染与宣纸留白。需要水滴效果时，可指定只让某一段边缘出现透亮的水光。

只安装这个 Skill 时，在仓库根目录运行以下命令。目标目录已有同名技能时请先比较本地版本。

```bash
mkdir -p ~/.codex/skills
cp -R skills/photo-ink-wash ~/.codex/skills/
```

在新对话里附上原片，输入

```text
用 $photo-ink-wash 做神庙同款实景彩墨。先生成渐变地图，再用它拼接原片和彩墨稿。保留人物和脚下的影子，让屋檐与石板路顺着原来的方向洇入宣纸。
```

默认先做一张可编辑的灰度地图。白色保留原片，黑色显示彩墨稿，灰色控制过渡。比如沿着船桨从握柄到桨叶渐渐变暗，手仍是实拍，桨叶就能化作墨笔。想先看分区，可以说“只出渐变地图，先不拼接”。

图像编辑工具负责生成画稿。[创作示例](skills/photo-ink-wash/references/visual-recipe.md)讲解怎样迁移到街巷和海岸。[两步合成指南](skills/photo-ink-wash/references/blending.md)提供导出地图和读取地图的命令。调整实拍占比时，换一张地图就能复用原片和彩墨稿。

## 双明信片 · Postcard Diptych

一个为旅行照片设计的 Codex Skill：先理解照片与参考图，再把照片、卡片、拍立得、文字和背景编排为独立图层，制作上下两张明信片组成的拼贴图。

支持单张样稿、局部修改和多张成组输出。随附 Python / Pillow 渲染器；既可阅读技能后由 Agent 制作，也可直接用 JSON 配置生成可复现的图片。

![湖景双明信片示例，下卡右侧为水面与睡莲的淡彩水墨](docs/synthetic-demo.png)

## 为什么分层

你可以只换一句诗、一个字体、某张照片的裁切、拍立得滤镜或背景。每次渲染都读取原始素材和明确的配置，便于保留接受过的版本。卡内水墨与卡外底图各用一个图层，照片和文字由脚本合成。

新作的上下两张横卡统一采用中国邮政常用的 148 × 100 毫米成品规格（37:25），整组用 3:4 竖版画布展示。上卡采用窄白条、大风景和叠压拍立得。下卡左侧放主照，右侧从入选照片里提炼一两个形态画成淡彩水墨。浓处让人认出源景，四周笔触逐渐融入卡纸，文字排在疏处。指定小照片、留白或另一种构图时，按指定形式处理。

## 安装双明信片 Skill

```bash
git clone https://github.com/JoyceJin0913/postcard-diptych-skill.git
cd postcard-diptych-skill
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r skills/postcard-diptych/requirements.txt
mkdir -p ~/.codex/skills
cp -R skills/postcard-diptych ~/.codex/skills/
```

如果目标目录已经存在，请先比较自己的修改再更新。使用新的 Codex 对话发现技能，然后输入：

```text
用 $postcard-diptych 从这些照片里挑选素材，参考上下双明信片结构做一张样稿。
先说明选片和构图；使用确定性脚本合成，文字保持可编辑。
```

适合的后续指令：

- “把右侧小图换成这张，检查人物裁切。”
- “拍立得只加一点低反差、暖色和细颗粒。”
- “用这句诗，保留原文并核对署名。”
- “背景从照片里提炼主题，保留米白纸面，换底图时沿用照片和排版。”
- “制作9张，先规划每张照片的角色和整组节奏。”

## 让背景呼应照片

技能会从入选照片或明确的用户主题中提炼一两个母题，结合卡片位置决定背景图案的尺度、密度和配色。例如枫叶的尖裂轮廓、湖水的宽缓水纹、建筑的线条节奏，都可成为轻量的背景元素。需要生成时，背景作为独立资产保存，并保留实际提示词；仅换背景会沿用已确认的照片、文字与版式。

可复用提示词模板、枫叶／湖水／城市示例和局部替换验收见 [主题背景指南](skills/postcard-diptych/references/background-prompts.md)。图像生成使用当前环境可用的图像工具，Pillow 渲染器负责接回图层与合成。

## 不用私人照片的快速试用

环境：Python 3.9+。运行合成示例，生成示例图片、原始占位素材和可编辑配置：

```bash
python3 skills/postcard-diptych/scripts/make_demo.py --output-dir /tmp/postcard-diptych-demo
```

示例的摄影位使用程序生成的图形。下卡水墨由 ImageGen 参考示例湖图中的水花、叶片和水纹绘制，已随技能打包，运行示例可离线复现。给同一命令加 `--right-panel photo` 并指定另一个输出目录，可查看小照片版。

## 用自己的照片

1. 将 `skills/postcard-diptych/assets/layout.example.json` 复制到自己的项目目录。
2. 为三个摄影位填写原片路径，为下卡右侧的 `lower-art` 提供与本组照片相配的水墨图。模板默认读取 `art/panel-wash.png`，相对路径从配置文件所在目录起算。需要留白时可移除该插画层。
3. 在 `fonts` 中提供中文和英文的字体文件。截图只能参考字形，不能自动提供原字体。
4. 根据主体位置调整 `focus`、文字框及显式换行，运行验证并渲染。

```bash
python3 skills/postcard-diptych/scripts/render.py --spec /path/to/layout.json --validate-only
python3 skills/postcard-diptych/scripts/render.py --spec /path/to/layout.json --output /path/to/postcard.png
```

生成双倍分辨率：

```bash
python3 skills/postcard-diptych/scripts/render.py --spec /path/to/layout.json --output /path/to/postcard-2x.png --scale 2
```

批次文件是配置路径的 JSON 数组，例如 `["page-01.json", "page-02.json"]`：

```bash
python3 skills/postcard-diptych/scripts/render.py --batch /path/to/batch.json --output-dir /path/to/rendered
```

配置格式与图层参数见 [layout-schema.md](skills/postcard-diptych/references/layout-schema.md)。照片分析、选片和视觉验收见 [design-workflow.md](skills/postcard-diptych/references/design-workflow.md)。

## 能力边界

渲染器负责本地合成、EXIF 转正、裁切、文字和局部滤镜。照片的内容理解、诗句查证和审美决策由使用技能的 Agent 与用户完成。它不自动连接苹果相册，也不是已经上架的小红书小工具。

若以后移植到网页或小红书小工具，可以复用这里的布局数据和设计规则，另写 Canvas 渲染与平台接入。小红书的联网、字体、存储和相册能力以届时官方规范为准。

中文字体及参考照片需要自行提供。仓库的示例使用合成图形，私人素材应放在忽略的 `local-projects/` 中。MIT 许可覆盖本项目原创代码与文档，不包含用户照片、第三方参考画面或额外字体。

## 验证

```bash
python3 -m unittest discover -s tests -v
```

## 设计来源

原有双明信片与实景彩墨的场景分析、抽象取舍与针对性修正方法参考了 Zeejay0 的 Gathered Scenes Zine v1.3。双明信片版式规范、实景彩墨流程和本地合成工具为本项目编写。

MIT License · JoyceJin0913
