# Layout specification v1

The renderer reads UTF-8 JSON. All asset and font paths are relative to the JSON file's directory, or explicitly absolute for a local project. Keep machine-specific paths out of shared examples. The renderer performs no networking and does not generate or reinterpret photographic subjects.

## Root object

```json
{
  "version": 1,
  "canvas": {"width": 1080, "height": 1440, "color": "#f3eee5", "grain": 0.018, "seed": 17},
  "fonts": {"cjk": "fonts/cjk.ttf", "latin": "fonts/latin.ttf"},
  "layers": []
}
```

- `version`: `1`.
- `canvas.width`, `canvas.height`: positive integer output size before `--scale`.
- `canvas.color`: paper/background color.
- `canvas.grain`: optional paper noise strength in `[0,1]`; `seed` makes it reproducible.
- `fonts`: aliases mapped to a local font path string, or an object with `path` and optional `index`. `index` selects a face within a font collection such as TTC; it defaults to `0` and must be a nonnegative integer. Existing string values continue to select index `0`. Use appropriate licensed font files for sharing. The default font is for ASCII-only demonstrations; non-ASCII text needs an explicit usable font.
- `layers`: paint order, from back to front. IDs must be unique. Rectangles and instant-photo frames are ordinary independent layers.

Every layer has `id`, `type`, and `box: [x,y,width,height]`, normalized to canvas size. Coordinates and dimensions must be finite and the box must fit the canvas. For a default 148 × 100 mm card, compute its height in pixels as `card_width_px * 100 / 148` before normalizing each dimension against its own canvas axis. Use the same width and height for both cards.

Lengths such as `font_size`, `stroke_width`, `radius`, shadow `blur`, and shadow `offset` are base-canvas pixels. `--scale 2` scales them with the image, producing 2160 × 2880 from a 1080 × 1440 plan.

To select a particular font-collection face while keeping a separate Latin font:

```json
{
  "fonts": {
    "cjk": {"path": "fonts/cjk.ttc", "index": 6},
    "latin": "fonts/latin.ttf"
  }
}
```

Collection indices depend on the actual font file; inspect that file to choose the intended family and weight. An unavailable index fails with the alias, path, and requested index instead of silently falling back to another face. Preflight and final rendering use the same selected face.

## Rectangle / cardstock

```json
{
  "id": "upper-card",
  "type": "rect",
  "box": [0.08888889,0.0625,0.82222222,0.41666667],
  "fill": "#fffefa",
  "stroke": "#e1ddd6",
  "stroke_width": 1,
  "radius": 0,
  "shadow": {"color":"#302921", "opacity":0.10, "blur":8, "offset":[0,4]}
}
```

Keep reference card edges square and upright. The instant-photo frame may have a slightly rounded outer edge and a thicker bottom margin. Paint its frame before its photograph; the two boxes specify the white margins without a separate framing engine.

## Photograph or background image

```json
{
  "id": "instant-photo",
  "type": "photo",
  "path": "photos/hiking.jpg",
  "box": [0.157,0.160,0.183,0.184],
  "fit": "cover",
  "focus": [0.52,0.65],
  "filter": {"preset":"instant", "strength":0.25, "seed":23}
}
```

- `path`: existing local image; the original is opened read-only. EXIF orientation is applied before cropping.
- `fit`: `cover` fills the box with cropping; `contain` keeps the whole photograph in the box.
- `focus`: desired crop focus, normalized within the original image; `[0.5,0.5]` is the center. Subject-aware cropping still needs review.
- `filter.preset`: `none` or `instant`.
- `filter.strength`: `[0,1]`, normally `0.15–0.35` for an unobtrusive instant-print effect.
- `filter.seed`: fixed noise seed. The filter operates only on that photograph.

A background asset is a photo layer near the beginning with `box:[0,0,1,1]`. Paint the two cards above it. Paper-only backgrounds need no image layer. The renderer does not search for or download background art.

Transparent PNG artwork retains its alpha in a photo layer. To add themed decoration while keeping an existing paper asset, place the transparent artwork after the paper and before the cards, with no instant-photo filter. See [background-prompts.md](background-prompts.md) for generating and reviewing these assets.

For the lower card's ink wash, place a `photo` layer **above the card and below its text**, sized to the right-hand panel. Match the asset's aspect ratio to the panel so the pale tips survive the crop. Leave space for the text inside the illustration and typeset it in separate `text` layers. An explicit small-photo treatment can use a smaller `box` with its own crop. For blank paper, omit the illustration layer. Existing layouts retain the treatment described by their layers.

## Text

```json
{
  "id": "poem-upper",
  "type": "text",
  "text": "山气日夕佳",
  "font": "cjk",
  "font_size": 22,
  "box": [0.083,0.094,0.155,0.040],
  "color": "#832e31",
  "align": "left",
  "line_height": 1.25,
  "tracking": 0
}
```

The text box's upper edge is the layout anchor. The renderer supports explicit newlines and wraps text to the box; text that cannot fit fails instead of silently clipping or changing the words. To match a reference, set line breaks, box dimensions, and font size deliberately. Check the target font's character coverage and appearance in the output; font file presence alone cannot guarantee every character exists.

Use a real CJK font for Chinese. Do not extract a font file from a screenshot or assume a vaguely similar generated glyph proves a font's identity. Keep the selected font file and its version stable in the local project; distribute it only with the required license.

## Batch

```json
["page-01/layout.json", "page-02/layout.json", "page-03/layout.json"]
```

Paths resolve relative to the batch file. Output names use each specification's filename stem, so use `page-01.json`, `page-02.json`, etc. when writing to a shared output directory. Duplicate stems fail rather than overwrite a previous page. Export pages sequentially to control memory.

## Layer-edit examples

Keep the specification as the editable source and save each accepted version. A text edit updates a `text` layer; a crop updates `focus`/`box`; an instant-film change updates one photo's `filter`; a background edit updates `canvas` or the background photo. Layer IDs remain stable across versions. Use original photos in every render so scaling and filtering do not accumulate across revisions.
