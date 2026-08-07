# Content workflow

## 1. Scene brief

Record these decisions before producing assets:

- scene ID, title, location, time, weather, mood, and narrative purpose;
- intended audience, content rating, target language, and tone;
- characters, voice notes, relationship, speaking side, and facing direction;
- camera framing, portrait crop, background aspect ratio, and UI safe zones;
- expected branches, rejoin points, terminal outcomes, and archive summary;
- whether the background is light or dark for downstream UI contrast.

Use reasonable defaults when the request is underspecified, but surface assumptions that materially influence the result.

## 2. Visual content

Inspect every supplied source before editing it. Preserve originals and record SHA-256 values for accepted inputs and outputs.

For dialogue portraits:

- lock face shape, features, hair, costume, accessories, palette, silhouette, and crop;
- use a stable upper-body crop and transparent background unless specified otherwise;
- normally point a left-side character toward screen-right and a right-side character toward screen-left;
- prevent hands, hair, weapons, or accessories from entering reserved text and control areas.

For backgrounds:

- default to a 16:9 PNG at 1920×1080 or larger;
- reserve the lower region for the dialogue box and protect any named navigation/control zones;
- depict the exact story location, time, weather, light direction, and mood;
- exclude baked dialogue UI, captions, logos, watermarks, and unintended people;
- use `imagegen` for raster generation or editing and retain only accepted finals plus useful QA artifacts.

If animation is requested, use `$whole-portrait-animation` for complete upper-body frame animation. Do not split eyes, brows, or lashes in this skill. Wait for its idle review approval before depending on talk or reaction actions.

## 3. Dialogue writing

Write English as dialogue originally conceived in English:

- prefer idiomatic wording, contractions, purposeful fragments, and character-specific rhythm;
- keep each line compact enough for the intended dialogue box;
- communicate emotion through word choice and subtext rather than stage directions in every line;
- avoid literal translation patterns, repeated names, redundant greetings, and exposition dumps;
- make choices express genuinely different intent, not cosmetic paraphrases;
- preserve factual and tonal continuity across rejoined branches.

Use `portrait_action` only when its ID is present in the matching character manifest. Omit it when a neutral portrait is correct.

## 4. Package and QA

Create `dialogue.json` and `archive-entry.json` from the bundled templates. Keep asset paths relative to the archive entry. Run the validator, then visually review the accepted art at runtime-equivalent scale.

Remove rejected generation variants from the delivery package. Keep source masters, accepted outputs, manifests, hashes, and QA results. Hand off data and assets without modifying engine code.
