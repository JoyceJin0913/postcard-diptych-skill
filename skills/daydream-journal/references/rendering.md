# 排版与更换气泡

在独立项目目录复制 [layout.example.json](../assets/layout.example.json) 为 `layout.json`。替换虚构场景、文件名、字体及文字。相对路径均以 JSON 所在目录为准。脚本从本地文件排版，插画和手写字稿需要提前准备。脚本无需其他 skill 或网络服务。

在技能目录用 Python 3.9+ 运行。已有相容环境时跳过安装。

```bash
python3 -m pip install -r requirements.txt
python3 scripts/render.py /path/to/layout.json --palette
python3 scripts/render.py /path/to/layout.json --check
python3 scripts/render.py /path/to/layout.json --output /path/to/v1
```

- 先填 `photos`，把全部不同原片映射为 ID 和路径。示例的 `sky` 没入选卡片，仍然参与取色。`--palette` 只读这些照片，按 EXIF 转正，用 48 × 48 缩略图等面积采样、相同缩略图去重，相邻色相共同投票。低彩度样本用于估计明暗。人工辨别不同裁切的副本和连拍。
- `ground`、`paper`、`ink`、`accent`、`light` 分别用于纸底、浅纸、深字、强调和亮字。需要微调时在根节点加入 `"palette": {"accent": "#305764"}` 等局部覆盖。换一组照片先去掉旧覆盖。随附纸纹仅按灰度使用。
- `--check` 在内存中试排，检查重复镜头、透明度、超框和常见缺字。仍需目检视线、遮挡、明暗和阅读顺序。`--output` 写入新目录，包含 `preview.png`、`pair.png`、`top.png`、`bottom.png`、实际色板 `palette.json` 和 `layers/`。保留原项目 JSON 和素材以便改字。

## 气泡三选一

`bubble` 为必填对象。以下是三种独立写法。用户说「想去海上吹风」可画一只迎风的小船，说「把气泡写成『等风来』」就逐字排印。

```json
{"art": "art/boat.png", "tail": "right", "box": [234, 87, 936, 482]}
```

```json
{"lines": ["等风来"], "font": "fonts/serif.ttf", "tail": "left", "box": [1100, 90, 936, 482]}
```

```json
{"sticker": "art/whole-cloud.png", "box": [220, 95, 710, 475]}
```

- `art` 只含透明内图，`lines` 为短句。这两种由脚本画云和小圆点。`tail` 指圆点落在云朵哪一边，默认向右下，主角在左侧时改 `left`。框含圆点。主体最好做成约 2:1 的紧凑构图，少留透明空边。气泡太小时先删掉无关道具。
- `sticker` 直接等比放入完整透明气泡，不加第二个框。删除 `tail`，方向由素材负责。换成其他模式时删除原内容键，沿用 `box`。仅换字时只改 `lines`，保留字体和位置。版本间复用同一组原片与手写稿，用不同的导出目录。
- 只有文字时无需画稿。最小配置可以使用两张原片和内置拉丁字体，适合先核对构图。正式制作请补齐题字与诗。

```json
{
  "photos": {"a": "a.jpg", "b": "b.jpg"},
  "slots": {"hero": {"source": "a"}, "scene": {"source": "b"}},
  "bubble": {"lines": ["A day at sea"]}
}
```

## 坐标与文字

整图 2430 × 3240。两张 2142 × 1206 的横卡分别位于 (144,405)、(144,1704)。`box` 为整数像素 [左, 上, 宽, 高]。外底和标题按整图计，其余按所在卡片计。

| 位置 | 默认框 | 图层 |
| --- | --- | --- |
| slots.backdrop | 0, 0, 2430, 3240 | 可省，虚化后融入纸底 |
| slots.hero | 0, 0, 2142, 1206 | 必填，上卡满版 |
| bubble | 234, 87, 936, 482 | 上卡独立透明层 |
| text.title | 220, 29, 1500, 455 | 合图最上层，单卡不切断标题 |
| slots.scene | 0, 0, 1008, 1206 | 必填，下卡左照 |
| text.arc | 39, 734, 930, 300 | 下卡波浪短句 |
| text.poem | 1032, 14, 1092, 345 | 下卡右侧主诗 |
| slots.detail | 1188, 420, 954, 537 | 贴右横照，省去时同步省去星标 |
| text.caption | 1032, 1034, 1092, 159 | 下卡收尾 |

- 每个 `slots` 条目用 `source` 指向不同的照片 ID。`crop` 是转正后 [左, 上, 右, 下] 比例。`focus` 是裁切后优先居中的 [x, y]，均在 0–1 之间，等比裁满。导出的照片层按表内位置粘贴，其余装饰层原点为各自画布的左上角。
- `text` 各段均可选。题字可用透明 `art` 替代字体，裁净外圈空白后让最后几笔跨入上卡。文字用 `lines` 指定换行，`font` 指向可用的字体，`index` 为字体集内从 0 开始的序号。默认字库适合拉丁文试排，中文需指定含所用字的字体，如宋体或思源宋体。标题用轻盈手写体，弧线用打字机体。
- `size` 固定字号，`step` 为基线间距，单位像素。不指定字号会从各区上限缩到最低 32 像素。`stretch` 是横向比例，默认 1。用 `color` 指定色板键。深色照片选亮字，浅色照片可改 `"color": "ink"`。省掉横照时可给诗段更大的 `box` 和行距。
