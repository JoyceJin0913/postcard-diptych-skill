---
name: postcard-diptych
description: Create and revise travel-photo postcard diptychs with two stacked cards, intentional photo pairing, restrained typography, and independently editable layers. Use for 双明信片、旅行照片拼贴、拍立得拼贴 or a series of postcard images from supplied photographs.
---

# 双明信片 · Postcard Diptych

Turn supplied photographs into a calm, personal travel diptych. Give photographs distinct roles, preserve the actual scenes, and make each requested revision addressable as a photo, crop, text, filter, frame, or background change.

## Choose the work mode

- **Analysis or planning:** explain the reference structure or propose photo roles; create no artwork or project files unless requested.
- **New artwork:** read the reference and photographs, choose a composition, then create a layered layout and render it with the bundled script when a deterministic composition is requested.
- **Revision:** reuse the last accepted layout and original source files. Change the requested properties; render a new sibling version. If only a flattened preview exists, explain which parts can be edited reliably and reconstruct layers when useful.
- **Series:** plan the whole set before rendering pages. Respect the requested count while reporting insufficient or overly repetitive source material. A pair of cards is not a fixed number of original photos.

If the task is image generation or photo editing, obey the host environment's image-tool rules. The bundled renderer is the implementation for an explicitly requested code-based, reproducible composition. Generated previews and deterministic renders must be described accurately.

Read [references/design-workflow.md](references/design-workflow.md) for scene analysis, pairing, visual hierarchy, and review criteria. Read [references/layout-schema.md](references/layout-schema.md) when producing or editing a render specification.

For a background that should relate to the photographs, read [references/background-prompts.md](references/background-prompts.md). It covers theme extraction, layout-aware prompt writing, standalone assets, and background-only revisions, with adaptable examples.

## Default composition

Use these as the starting template, not restrictions on a user's different reference:

- For new work, size each card to **148 × 100 mm** in landscape (aspect ratio **37:25**), a common China Post format. Stack two equal cards with aligned sides on a portrait 3:4 presentation canvas, normally 1080 × 1440 px. For individual print files, set the trim size to 148 × 100 mm. Revisions use the accepted card sizes unless the user requests resizing.
- On the upper card, place a narrow white strip at left, a large scenic photo at right, and an upright instant-photo frame overlapping their internal boundary.
- On the lower card, place a full-height photograph on the left. On the right, default to a light ink-and-color wash (淡彩水墨) drawn from the selected photos. Give one recognizable motif enough pigment and scale to hold its own beside the photo. Let its outer brushstrokes taper and fade individually into the card paper on all sides. Choose the focal area's position from the scene.
- Place editable text in quieter parts of the wash. A few light strokes can approach or pass behind the lettering when it still reads easily. Keep each passage together, and follow the user's choices for language, grouping and position. A request for a small photo, another treatment or blank paper overrides the wash. Revisions inherit the accepted treatment.
- Warm ivory paper and restrained texture by default. Background illustration is optional and remains subordinate to the cards. Use a small dark red ink family, compact Song/Ming-style Chinese, and a smaller upright typewriter-style Latin face when that fits the reference.
- A modest instant-film filter may affect the image inside the instant-photo frame. Frame geometry and image processing are separate controls.

## Practical workflow

1. **Read the reference.** Record canvas ratio, card boxes, photo slots, text anchors, overlap order, material, and apparent font character. A screenshot gives font appearance, not an identifiable font file.
2. **Read the photographs.** Make a concise scene card for each: subject, orientation, meaningful spatial relationships, dominant direction, color/value weight, quiet regions, and safe cropping area. A contact sheet can help with many photos.
3. **Set the design intent.** Assign photos to their roles and honor any locked choices. For the lower-right panel, note which scene detail it recalls, where the strongest marks belong, where the words will sit and which lines should carry through the composition. Keep this brief with the working layout for later revisions.
4. **Write a layout specification.** Give every layer a stable ID. Keep text verbatim and explicit. Use real font files for multilingual output. Keep source photographs separate from generated background assets.
5. **Prepare the artwork.** For the default panel, prompt the image tool for the wash alone at the panel's aspect ratio. Describe the source motif, its direction, the concentrated pigment, the edges that dissolve and the quiet space for type. Request transparent strokes or a ground matched to the actual card. Place the asset above the card and below the text. The outer background has its own optional asset and prompt as described in [background-prompts.md](references/background-prompts.md).
6. **Inspect the finished composite at three sizes.** At phone size, check that the photo leads and the panel motif remains recognizable. At reading size, read each passage and inspect how pigment meets the paper around it. At detail size, trace visible contours across foliage or other occlusion, checking direction, width and the fade at the ends. Correct the affected layer, then review the composition again. See the review examples in [design-workflow.md](references/design-workflow.md).

Use user-supplied text exactly. For a requested existing poem or quotation, verify the wording and author from a reliable source; do not fabricate an attribution. Use explicit line breaks and check every character in the final render. Dates and places require user input or reliable metadata.

## Render tools

The renderer needs Python 3.9+ and Pillow. Install dependencies from this skill folder:

```bash
python3 -m pip install -r requirements.txt
```

Validate without writing an output image:

```bash
python3 scripts/render.py --spec /absolute/path/layout.json --validate-only
```

Render one page:

```bash
python3 scripts/render.py --spec /absolute/path/layout.json --output /absolute/path/postcard-v1.png
```

Render a prepared set sequentially; see the schema reference for the batch format:

```bash
python3 scripts/render.py --batch /absolute/path/batch.json --output-dir /absolute/path/rendered
```

`assets/layout.example.json` contains the reference geometry and placeholder image/font paths. Copy it into the local project and resolve those paths before rendering. The repository also includes a synthetic demo generator so installation can be checked without personal photographs.

## Revision contract

Keep the accepted specification plus original assets as the editable source. Resolve references such as “最开始的底色” against accepted versions; clarify only if multiple materially different targets remain plausible.

Examples:

- “字体像参考图”：change the selected font file, size, tracking, and alignment.
- “拍立得再旧一点”：change that photo layer's filter strength; keep grain seeds fixed for reproducibility.
- “换底图／背景和照片主题相关”：follow the background-prompt reference; replace only the background asset or paper settings in a sibling version, preserving the accepted foreground layers.
- “换一句诗”：replace the relevant text and attribution layers; recheck text fit.
- “换照片”：replace the source and crop of that photo slot; recheck subject safety.
- “竹子还是接不上”：trace the stem on both sides of the overlapping leaves in the composite. Redraw the affected section along its intended curve and recheck the surrounding wash against the actual paper.

Do not repeatedly feed flattened generated images back as the original photography. If a render is regenerated from source, intentional crops, resizing, and filters are reproducible operations; do not describe them as bit-for-bit preservation of all original pixels.

## Deliver

Show the artwork and briefly explain the central selection/composition choice. Link the output and editable specification when useful. Keep originals and local project paths out of published examples. Publishing a skill or a project does not by itself authorize publishing its source photographs, private metadata, or third-party reference artwork.

For generated artwork, keep the panel wash and any outer background as separate assets with their respective final prompts in the local project. Record the image tool used and assess the result on the finished card.

This workflow adapts scene reading, restraint, and targeted review from Gathered Scenes Zine. Follow this diptych reference and user intent for ratio, borders, language, text length, and background density; the other style's 3:5 ratio, torn seams, and structural high-chroma color are not defaults here.
