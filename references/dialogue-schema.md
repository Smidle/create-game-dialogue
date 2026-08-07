# Dialogue content schemas

## `dialogue.json`

Top-level fields:

- `start` (string, required): ID of the first node.
- `nodes` (object, required): map of unique node IDs to node objects.

Node fields:

- `speaker` (non-empty string, required): must match a character `speaker` in the archive entry.
- `side` (`left` or `right`, required): must match that character's archive side.
- `text` (non-empty string, required): the displayed line.
- `portrait_action` (non-empty string, optional): action declared by the character's portrait manifest.
- `next` (string, optional): target node ID.
- `choices` (array, optional): two or more objects with unique, non-empty `label` values and valid `next` targets.

A node must not contain both `next` and `choices`. A node with neither is terminal. Every node must be reachable from `start`. A valid reachable graph may end, rejoin, or contain an intentional loop.

## `archive-entry.json`

Fields:

- `schema_version` (integer): currently `1`.
- `id` (kebab-case string): stable scene identifier.
- `title`, `location`, `summary` (non-empty strings).
- `dialogue` (relative path): points to the scene's `dialogue.json`.
- `background` (relative path): points to a PNG background.
- `light_background` (boolean): informs downstream UI contrast selection.
- `characters` (non-empty array): character records.
- `sha256` (object, optional): expected lowercase SHA-256 strings for `dialogue` and `background`.

Character fields:

- `id` (unique kebab-case string).
- `speaker` (unique display string used in dialogue nodes).
- `side` (`left` or `right`).
- `portrait` (optional relative path to a static portrait).
- `portrait_manifest` (optional relative path to an animation manifest).

If a portrait manifest exists, the validator accepts action IDs declared in its `planned_actions` array or its `actions` object/array. When dialogue names an action without a manifest, validation emits a warning because the action cannot be confirmed.

## Asset rules

- Archive paths resolve relative to `archive-entry.json`.
- The background must be PNG, at least 1280×720, and within 0.03 of a 16:9 aspect ratio.
- The validator computes SHA-256 for the dialogue, archive entry, background, portraits, and manifests it can read.
- If optional expected hashes are present, they must match the computed values.
