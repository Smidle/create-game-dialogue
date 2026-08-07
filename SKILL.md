---
name: create-game-dialogue
description: Create and package game-dialogue content, including scene briefs, opposing character portrait requirements, location backgrounds, natural English dialogue, branches, archive entries, and content QA. Use for 游戏对话内容制作、角色立绘需求、场景背景图、自然英文对白、本地化、分支对话、历史对话档案、dialogue.json、archive-entry.json, or dialogue-content validation. This skill produces content assets and metadata only; it does not create or modify Godot UI, scenes, scripts, or runtime code.
---

# 游戏对话内容制作

Produce a self-contained, engine-ready dialogue content package without changing the game runtime.

## Keep the boundary explicit

- Create scene briefs, visual requirements, raster assets, dialogue data, archive metadata, and QA reports.
- Do not create or edit Godot UI, scenes, scripts, input handling, state machines, or other runtime code.
- When integration is requested, hand off paths, schemas, dimensions, hashes, and action IDs to the runtime implementer.

## Read the relevant guidance

1. Read [references/content-workflow.md](references/content-workflow.md) for every task.
2. Read [references/dialogue-schema.md](references/dialogue-schema.md) before creating or validating JSON.
3. Read [references/visual-qa.md](references/visual-qa.md) before accepting generated portraits or backgrounds.
4. When raster art must be generated or edited, use the available `imagegen` skill and follow its instructions.
5. When complete upper-body animation is requested, invoke `$whole-portrait-animation`. Do not reproduce its animation workflow here. Respect its identity-lock and idle-approval gates before planning dialogue actions around its output.

## Establish the content brief

Resolve the location, time, mood, story purpose, participants, speaking sides, portrait facing, background brightness, safe zones, output language, branch intent, and required archive metadata. State any reasonable assumptions that affect the content.

Keep character directions readable: a left-side portrait normally faces right, and a right-side portrait normally faces left. Record exceptions explicitly.

## Produce the content package

1. Write a concise scene brief and an identity-safe portrait brief for every character.
2. Generate or edit the background and static portraits with `imagegen` when requested.
3. Delegate animated upper-body portraits to `$whole-portrait-animation` only when requested.
4. Write dialogue in natural, idiomatic English unless the user requests another language. Preserve distinct voices, keep lines screen-readable, and avoid translation-like phrasing or exposition dumps.
5. Model meaningful choices with valid targets. Give each branch a terminal node or an intentional rejoin/loop.
6. Copy [assets/templates/dialogue.json](assets/templates/dialogue.json) and [assets/templates/archive-entry.json](assets/templates/archive-entry.json), then replace all anonymous example values.
7. Keep paths in the archive entry relative to that file whenever practical.

## Validate before handoff

Run:

```bash
python3 scripts/validate_dialogue_content.py \
  --dialogue /absolute/path/to/dialogue.json \
  --archive-entry /absolute/path/to/archive-entry.json \
  --report /absolute/path/to/dialogue-content-qa.json
```

Treat every validation error as blocking. Review warnings manually. Also inspect portraits and backgrounds at their intended on-screen size; structural validation does not replace visual QA.

## Deliver

Report:

- scene brief and writing assumptions;
- accepted portrait/background paths and dimensions;
- `dialogue.json`, `archive-entry.json`, and QA report paths;
- graph statistics, asset SHA-256 values, warnings, and unresolved issues;
- optional portrait action IDs supplied by `$whole-portrait-animation`;
- a clear note that runtime integration is outside this skill's scope.

Do not include rejected generations, project-specific source material, or unrelated runtime files in a reusable skill or content handoff.
