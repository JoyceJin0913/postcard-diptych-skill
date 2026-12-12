# 主题相关背景：提炼、提示词与局部替换

用于新作的主题背景，以及“背景能不能和这些照片相关”“换成枫叶背景”等修改。目标是让纸面与照片有联系，同时让照片与文字保持主次。用户已指定的底色、画法和布局优先；纯纸纹也可以是完整方案。

## 1. 从当前素材写一个背景简案

参考已选照片的 Scene Card，用以下字段作简短记录；不需要向用户逐项提问。

| 字段 | 决策依据 |
| --- | --- |
| 主题依据 | 用户明确要求，或入选照片中反复出现的形态、颜色、光线与运动方向。不要从地名自动补旅游符号、季节或地标。 |
| 保留母题 | 选择一两个可识别特征，例如尖裂枫叶、横向水纹、弯曲小径或屋檐节奏。混合题材可选共同的色彩、线条或材质，不必拼上每个物件。 |
| 简化方式 | 将叶丛归成少数大形、将水面归成宽缓线带、将建筑归成轮廓或疏密节奏。保留决定主题的形态，省去密集微细节。 |
| 底色与画法 | 延续已确认纸面；新作可从暖米白开始，也可按用户要求选择冷白、照片底图或其他材料。枫叶不必总用水彩。 |
| 配色与反差 | 从照片取一两种呼应色，降低其面积、饱和度或反差。照片越密、越鲜艳，背景通常越安静；不机械把所有背景都变成灰淡色。 |
| 可见区与密度 | 从当前卡片位置找出外边距、卡间和底部等可见区域，决定图案放在哪里、露出多少；不固定为左上与右下。 |
| 避免内容 | 删去无关母题，以及本应由前景负责的人物、文字、日期、卡片等内容。 |

例：照片包含红枫、金叶和深色屋檐，用户要求枫叶背景；可取“尖裂枫叶＋细枝”，沿用米白纸，以浅朱红与琥珀色少量点缀。这里的主题来自照片与用户要求，不来自对地点的联想。

## 2. 先看布局，再规定装饰位置

读取当前 `layout.json` 的画布比例与卡片 `box`。背景在两张卡片后方连续铺满，生成资产中不需要画出卡片占位框。

- 把真实可见的外缘、卡间、底部空间描述给生成工具。卡片内部将被覆盖，可保持低信息纸面。
- 给装饰安排具体的尺度和密度，例如“一小枝”“两三条宽缓水纹”，不要只写“高级、留白、氛围感”。
- 保留安静的阅读路径，避免四周等密度的装饰边框。卡间是否放图案取决于当前布局和视觉重量。
- 使用示例默认布局时，外边距约为左 8%、右 8%，顶部约 8.6%，底部约 9.7%；卡间约为高度 44%–48.7%。这些是该布局的可见区域参考，换布局后重算。
- 图案位置不合适时调整背景提示词；单独换背景不为腾出装饰空间而移动卡片、缩小照片或改变文字。

## 3. 独立插画背景提示词模板

以下模板适用于纸面／插画背景。先替换花括号；按实际需要精简，使用生成工具能理解的语言即可。

```text
Asset: a standalone {canvas_ratio} background for an existing two-card photo collage.
Request: relate the background to {theme supported by the photos or user request}.
Base and medium: {accepted paper color and texture}; {chosen illustration medium}.
Motifs: {one or two recognizable source-derived forms}, simplified as {large shapes or broad rhythms}; preserve {features that make the motif recognizable}.
Palette and visual weight: {one or two echo colors}; {area, contrast and saturation appropriate to the photographs}.
Placement: {motif scale and density in actual visible background regions}. Keep {quiet regions based on the current card layout} low-information.
Generate only the background artwork. The existing cards, photographs, people, text and dates will be composited separately.
Avoid: generated cards, placeholder rectangles, frames, text, dates, logos, card shadows, {unrelated motifs}, dense microdetail and distracting stains.
```

这里的“不生成照片”只约束独立插画资产。用户要求照片作底图时，应使用其授权照片与可复现的裁切、反差处理，不套用插画提示词。

若用户要求原纸底保持不变、只增加主题装饰，可生成透明 PNG 装饰层，放在原纸底之上、卡片之下。提示词改为“generate only sparse motifs on transparency; do not generate or recolor the paper; all unmarked areas remain transparent”，并按工具要求启用真正的透明输出。这样无需让模型重画纸面；不要将“延续纸色与质感”和“精确保留原纸底像素”混为一谈。

默认用文字描述抽象母题即可。需要视觉参考时仅提供必要且已授权的背景／风格参考，遵守当前环境的图像工具规则；不把人物照片或整张拼贴作为生成独立背景的默认输入。

### 示例 A：秋日枫叶与米白纸

适用于照片确有枫叶或用户明确要求枫叶，且当前布局在左上、右下有可用外缘空间的情况。

```text
Generate only a portrait 3:4 background for a two-card autumn photo collage. Warm ivory paper with fine natural fibers and restrained translucent watercolor. Use recognizable Japanese maple leaves with five to seven pointed lobes and slender branches; simplify them into a few quiet forms. A small cropped branch enters at the upper-left outer edge; a smaller sprig touches the lower-right outer edge, with two or three detached leaves near the bottom margin. Pale vermilion, faded terracotta and light amber accents, with much lower visual weight than the red-and-gold photographs. Keep the central card-covered area and the narrow card gap calm ivory. No photographs, people, cards, placeholder rectangles, borders, text, dates, logos or card shadows. Avoid green oval leaves, dense foliage, unrelated mountains and heavy tea stains.
```

### 示例 B：湖水与岸线

```text
Generate only a portrait 3:4 paper background for a lakeside photo collage. Use soft ivory paper and two or three broad, translucent blue-green ripple bands inspired by horizontal lake reflections. Let them skim the exposed bottom margin and fade into paper; a single simplified reed silhouette may touch one side if reeds appear in the selected photos. Keep the areas around the cards quiet and low contrast. No invented mountains, boats or birds; no photographs, cards, frames, text, dates, logos or card shadows. Avoid detailed wave patterns and a full illustrated landscape.
```

### 示例 C：城市建筑的线条节奏

```text
Generate only a portrait 3:4 background for an urban travel photo collage. Follow the accepted cool off-white paper base. Abstract the photographed facade rhythm into a few sparse slate-blue and warm-gray linear blocks at the exposed side and bottom margins, without reproducing a skyline. Leave generous quiet paper around the card edges. No invented landmarks, tourism symbols, foliage, photographs, people, cards, frames, text, dates, logos or card shadows. Keep the architecture-derived marks subordinate to the real photographs.
```

这些是可修改的起点，主题、色彩、画法与位置都应随当前照片和布局变化；不自动把秋日模板套到湖水或城市照片上。

## 4. 生成、接回图层与验收

1. 按当前环境的图像工具规则生成独立背景资产。没有可用工具时保留已接受背景，并可交付提示词；不声称已完成生成。
2. 将最终资产复制到当前作品项目中，例如 `assets/background-v2.png`；保存实际使用的最终提示词，例如 `assets/background-prompt-v2.txt`，并记录工具。公开技能示例只存通用提示词与抽象参数。
3. 背景修改从已接受配置复制一个同级新版本。已有背景图层时只更改对应的 `path`，或用户要求的纸面设置；没有背景图层时新增一个稳定 ID 的 `photo` 图层，通常为 `box: [0, 0, 1, 1]`，放在所有卡片之前。透明装饰层则置于原纸底之后、所有卡片之前，保留 alpha 且不加拍立得滤镜。若新资产已经有纸纹，避免再叠加很强的画布颗粒。
4. 校验配置并用原始照片重新渲染。检查非背景图层的路径、裁切、文字、字体、边框、滤镜、层序和几何参数与已接受版本一致。对不透明卡片，可比较卡片内部像素确认局部替换；卡片外部半透明阴影随底图混合而变化是正常的。
5. 在合成图的缩略图中检查照片是否仍先被看到；在大图中检查母题辨识度、纸纹、边缘拥挤和颜色竞争。背景单独好看不足以通过验收。
6. 过密时减少元素与微细节；抢眼时降低局部反差、面积或色彩强度；主题不明时修正母题形态。只修背景，再合成检查，不让生成工具重画已确认的人物、照片或文字。

交付合成后的成品与可编辑配置；按需附上背景资产和最终提示词，方便用户复用或继续调整。
