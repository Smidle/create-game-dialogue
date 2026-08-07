# Visual QA

## Portraits

- Confirm face, hair, costume, accessories, palette, silhouette, and crop remain on model.
- Confirm left and right characters face into the conversation unless the brief records an exception.
- Check transparency, edge cleanup, missing features, duplicated details, and unintended cropping.
- Review the portrait at its intended on-screen size, not only zoomed in.
- For animation, use the QA requirements and approval gates from `$whole-portrait-animation`.

## Backgrounds

- Confirm the image depicts the named location, time, weather, light direction, and mood.
- Confirm 16:9 framing, adequate resolution, and protected dialogue/navigation safe zones.
- Verify that portrait focal areas remain readable against the background.
- Check for baked UI, captions, logos, watermarks, malformed objects, unintended characters, and visual seams.
- Verify `light_background` against the portion of the image behind UI, not only the image-wide average.

## Composite review

Create a temporary still composite at the intended game resolution when necessary to assess scale, overlap, and readability. The composite is a QA artifact only; this skill must not implement or modify runtime UI.

Record accepted asset paths, dimensions, SHA-256 values, and any approved exceptions. Remove rejected variants from the final content package.
