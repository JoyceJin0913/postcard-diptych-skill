---
name: photo-ink-wash
description: "Create or revise a continuous photo and Chinese colored ink artwork, or prepare its editable grayscale blending map. Use for 实景彩墨、神庙同款、原片与水墨拼接、中心实拍四周水墨、实景彩墨渐变地图 or a water-edge variation. For stacked postcard layouts use a postcard workflow instead."
---

# 实景彩墨 · Photo Ink Wash

Make a single image. The default “神庙同款” keeps the real subject and some of its surroundings in focus. One or two recognizable forms change material mid-gesture, from camera detail to expressive Chinese colored ink. Water spreads through the paper at different rates. Keep quiet areas where the paper itself completes a shape.

Use the original framing and aspect ratio unless directed otherwise. Default to an unlettered work. No automatic titles, stamps, postcard panels, torn strips, straight cutoffs, circular frames or extra scenery. An explicit user choice takes precedence.

For a plan, critique or prompt only, work from the available photo or description and return the requested text. Skip rendering and image delivery.

## Work from the photograph

1. **Identify the source.** Separate the photograph to edit from style references. Use references for pigment behavior, line weight, edge softness and space. Do not import their people, landmarks, colors or words by default. For an edit, ask for the source only if missing.
2. **Locate the photographic core.** Identify the minimum that makes the scene specific, its relative positions, the strongest direction, the heaviest areas and a place for quiet paper. Protect real faces, gesture, silhouettes, important inscriptions and contact shadows. Include some ground or architecture to seat the subject. Keep the center of attention where it already falls, even off center.
3. **Choose one or two crossings.** For each, specify a photographic start, the direction through the transition, and the final brush mark. Favor a line that already travels from detail to a quiet area, such as an eave or oar. A broad shadow can turn into an ink mass. If a boundary cuts a face or hand, move the boundary. When the subject is small, let the wash occupy more space. Do not enlarge the subject to fill a template.
4. **Map the abstraction.** In painted areas, retain a defining shape, group repeats into a few masses, remove clutter, turn a specific contour into a brush gesture and choose what paper will stand in for. Start by dropping roughly two thirds of incidental detail. Simplify foliage and crowds before reducing architecture that identifies the place. Choose the dominant mark from the source (contour, broad wash or repeated stroke). Leave visible paper within the painting as well as at its edges.
5. **Place pigment.** Lift a warm or cool accent from the photo and let it run along a chosen form. Support it with varied ink values, a second muted hue if useful, and the ivory of the paper. Place dense ink near an actual shadow. Use water to lose edges selectively, and let a few marks penetrate the photo. Avoid a uniform feathered halo.

## Prepare the gradient map first

Read [the visual recipe](references/visual-recipe.md) for examples of crossings and [the blending guide](references/blending.md) for the two-stage file workflow. Work on the oriented source canvas. Use the host's permitted mask and compositing tools. For a requested code workflow where permitted, the bundled helper supports both stages.

1. **Save a separate map.** Before painting or compositing, translate the scene analysis into an 8-bit grayscale PNG at final size. White (255) keeps the original photograph, black (0) reveals the ink artwork, and gray gives the photograph a weight of gray / 255. Place white over the protected core. Draw a narrow transition along sharp contours and wider ones through foliage or reflections. Run a directional fade along a crossing, such as the oar from grip to blade. Keep the same white/black convention even when swapping the layout. Use a supplied map directly if available.
2. **Inspect the map against the source.** Confirm faces, fingers and key marks are solid white, painted areas reach black, and gray follows the selected forms without a uniform halo. Adjust locally and save a new version if necessary. For a map-only request deliver it here. Pause for review only if requested. Otherwise continue with this exact map.

## Paint and composite

1. Use the host's image editing tool with the original photograph. Translate the map into spatial instructions. Specify the endpoints of each crossing, alignment landmarks and where to leave paper. Paint one continuous scene beneath the whole transition, extending into the protected area enough to avoid gaps. Keep the grayscale map out of the visible design. Reuse a matching existing artwork when supplied.
2. Compare widely separated landmarks and verify a third before blending. If the artwork moved, correct its geometry or update the alignment and inspect the map again. Composite the oriented original over the art through the saved map. With the helper, use `--map-only` first and `--map-input` for the composite. Preserve any hand edits. Never regenerate the weights during this step.
3. If tools allow only generation, use the planned transitions in the edit and report which files or exact compositing steps could not be produced. A generated likeness alone cannot guarantee original pixels.

## Inspect and correct

- **Thumbnail.** The eye lands on the real subject. The painted portion has a legible subject or gesture of its own. If it reads as a tinted blur or a token line, restore a recognizable motif with fewer, larger strokes.
- **Normal size.** Trace each selected form across the join. Match angle, perspective, width and position. A broken oar or extra arch calls for a geometry correction. A bright ring calls for interrupted washes and less contrast at the edge. More blur will not fix misalignment.
- **Full size.** Compare faces, hands, clothing, letters and count of key subjects against the source. Check for doubled silhouettes, clipped shadows and dark fringes. Fix only the failing area, then recheck the actual export. A mask check alone cannot judge the painting.
- **Revision.** For a change to how much photography shows, revise the map alone and recomposite from the same source and artwork. For a brushwork change, keep the map if geometry still matches. Avoid compounding edits on flattened copies. For a series choose new crossings per photo.

Deliver the final image and a link to the editable map when available. Explain one visible connection in the user's language. Mention any unresolved fidelity issue and distinguish a resized export from native detail. Keep personal images and working masks out of shared skill files.
