---
name: photo-ink-wash
description: "Create or revise one continuous artwork from a supplied photograph, keeping the real focal subject while the surrounding scene flows into Chinese colored ink on xuan paper. Use for 实景彩墨、照片与水墨自然拼接、神庙同款、中心实拍四周水墨、湿墨洇染 or a requested water-edge variation. For stacked postcard layouts use a postcard workflow instead."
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

## Make the artwork

Use the host's image editing tool with the actual source. Read [the visual recipe](references/visual-recipe.md) for the temple example, prompt pattern, portrait and landscape adaptations, and optional variants. Translate the choices above into visible details in the request. Specify relative landmarks, the photo area, the treatment of both ends of each crossing and what stays empty. Generate a single continuous scene. An image model can redraw even a protected subject.

For faithful photography, compare with the original and restore the core from the source when permitted. Align at widely separated landmarks before blending. Keep the painted continuation outside the fully protected area. Use the available native compositor under the host's image-editing rules. For an explicitly requested code-based, reproducible workflow, [the local blend guide](references/blending.md) documents the bundled Pillow helper, geometry limits and mask checks. It operates on an existing edited image. If restricted to generation, label the result as a generated interpretation and do not claim unchanged pixels.

## Inspect and correct

- **Thumbnail.** The eye lands on the real subject. The painted portion has a legible subject or gesture of its own. If it reads as a tinted blur or a token line, restore a recognizable motif with fewer, larger strokes.
- **Normal size.** Trace each selected form across the join. Match angle, perspective, width and position. A broken oar or extra arch calls for a geometry correction. A bright ring calls for interrupted washes and less contrast at the edge. More blur will not fix misalignment.
- **Full size.** Compare faces, hands, clothing, letters and count of key subjects against the source. Check for doubled silhouettes, clipped shadows and dark fringes. Fix only the failing area, then recheck the actual export. A mask check alone cannot judge the painting.
- **Revision.** Reuse the original and accepted artwork as separate inputs. Preserve successful areas, avoid compounding edits on flattened copies, and save a new version. For a series choose new crossings per photo.

Deliver the image and a short explanation of one visible connection in the user's language. Mention any unresolved fidelity issue and distinguish a resized export from native detail. Keep personal images and working masks out of shared skill files.
