#!/usr/bin/env python3
"""Validate a game-dialogue package using only the Python standard library."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
from typing import Any


KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SIDES = {"left", "right"}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    if len(header) < 24 or header[:8] != PNG_SIGNATURE or header[12:16] != b"IHDR":
        raise ValueError("file does not contain a valid PNG IHDR header")
    return struct.unpack(">II", header[16:24])


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def resolve_asset(entry_path: Path, value: str) -> Path:
    return (entry_path.parent / value).resolve()


def collect_actions(manifest: Any) -> set[str]:
    actions: set[str] = set()
    if not isinstance(manifest, dict):
        return actions
    planned = manifest.get("planned_actions", [])
    if isinstance(planned, list):
        actions.update(item for item in planned if nonempty_string(item))
    declared = manifest.get("actions", {})
    if isinstance(declared, dict):
        actions.update(key for key in declared if nonempty_string(key))
    elif isinstance(declared, list):
        for item in declared:
            if nonempty_string(item):
                actions.add(item)
            elif isinstance(item, dict) and nonempty_string(item.get("id")):
                actions.add(item["id"])
    return actions


def add_asset_hash(report: dict[str, Any], label: str, path: Path) -> str | None:
    if not path.is_file():
        return None
    value = sha256_file(path)
    report["hashes"][label] = {"path": str(path), "sha256": value}
    return value


def validate_archive(
    archive: Any,
    archive_path: Path,
    dialogue_path: Path,
    report: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], Path | None]:
    errors = report["errors"]
    warnings = report["warnings"]
    characters: dict[str, dict[str, Any]] = {}
    background_path: Path | None = None

    if not isinstance(archive, dict):
        errors.append("archive entry must be a JSON object")
        return characters, background_path

    if archive.get("schema_version") != 1:
        errors.append("archive schema_version must be 1")
    scene_id = archive.get("id")
    if not nonempty_string(scene_id) or not KEBAB_RE.fullmatch(scene_id):
        errors.append("archive id must be a non-empty kebab-case string")
    for field in ("title", "location", "summary", "dialogue", "background"):
        if not nonempty_string(archive.get(field)):
            errors.append(f"archive {field} must be a non-empty string")
    if not isinstance(archive.get("light_background"), bool):
        errors.append("archive light_background must be a boolean")

    if nonempty_string(archive.get("dialogue")):
        declared_dialogue = resolve_asset(archive_path, archive["dialogue"])
        if declared_dialogue != dialogue_path.resolve():
            errors.append(
                "archive dialogue path does not resolve to the supplied --dialogue file"
            )
        if not declared_dialogue.is_file():
            errors.append(f"archive dialogue file is missing: {declared_dialogue}")

    if nonempty_string(archive.get("background")):
        background_path = resolve_asset(archive_path, archive["background"])
        if background_path.suffix.lower() != ".png":
            errors.append("archive background must use the .png extension")
        if not background_path.is_file():
            errors.append(f"background file is missing: {background_path}")
        else:
            try:
                width, height = png_dimensions(background_path)
                report["background"] = {
                    "path": str(background_path),
                    "width": width,
                    "height": height,
                    "aspect_ratio": round(width / height, 6) if height else None,
                }
                if width < 1280 or height < 720:
                    errors.append("background must be at least 1280x720")
                if not height or abs((width / height) - (16 / 9)) > 0.03:
                    errors.append("background aspect ratio must be within 0.03 of 16:9")
            except (OSError, ValueError, struct.error) as exc:
                errors.append(f"invalid background PNG: {exc}")
            add_asset_hash(report, "background", background_path)

    seen_ids: set[str] = set()
    seen_speakers: set[str] = set()
    raw_characters = archive.get("characters")
    if not isinstance(raw_characters, list) or not raw_characters:
        errors.append("archive characters must be a non-empty array")
        return characters, background_path

    for index, character in enumerate(raw_characters):
        prefix = f"archive characters[{index}]"
        if not isinstance(character, dict):
            errors.append(f"{prefix} must be an object")
            continue
        character_id = character.get("id")
        speaker = character.get("speaker")
        side = character.get("side")
        if not nonempty_string(character_id) or not KEBAB_RE.fullmatch(character_id):
            errors.append(f"{prefix}.id must be a kebab-case string")
        elif character_id in seen_ids:
            errors.append(f"duplicate character id: {character_id}")
        else:
            seen_ids.add(character_id)
        if not nonempty_string(speaker):
            errors.append(f"{prefix}.speaker must be a non-empty string")
            continue
        if speaker in seen_speakers:
            errors.append(f"duplicate character speaker: {speaker}")
            continue
        seen_speakers.add(speaker)
        if side not in SIDES:
            errors.append(f"{prefix}.side must be left or right")

        details = {"id": character_id, "side": side, "actions": None}
        for field in ("portrait", "portrait_manifest"):
            value = character.get(field)
            if value is None:
                continue
            if not nonempty_string(value):
                errors.append(f"{prefix}.{field} must be a non-empty path when present")
                continue
            asset_path = resolve_asset(archive_path, value)
            if not asset_path.is_file():
                errors.append(f"missing {field} for {speaker}: {asset_path}")
                continue
            add_asset_hash(report, f"{speaker}:{field}", asset_path)
            if field == "portrait_manifest":
                try:
                    manifest = load_json(asset_path)
                    details["actions"] = collect_actions(manifest)
                except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                    errors.append(f"invalid portrait manifest for {speaker}: {exc}")
        characters[speaker] = details

    expected_hashes = archive.get("sha256")
    if expected_hashes is not None:
        if not isinstance(expected_hashes, dict):
            errors.append("archive sha256 must be an object when present")
        else:
            actual = {
                "dialogue": sha256_file(dialogue_path) if dialogue_path.is_file() else None,
                "background": (
                    sha256_file(background_path)
                    if background_path is not None and background_path.is_file()
                    else None
                ),
            }
            for label in ("dialogue", "background"):
                expected = expected_hashes.get(label)
                if expected is None:
                    continue
                if not isinstance(expected, str) or not SHA256_RE.fullmatch(expected):
                    errors.append(f"archive sha256.{label} must be 64 lowercase hex characters")
                elif actual[label] != expected:
                    errors.append(f"archive sha256.{label} does not match the file")

    if len({item.get("side") for item in characters.values()}) < min(2, len(characters)):
        warnings.append("multiple characters share one side; confirm this is intentional")
    return characters, background_path


def validate_dialogue(
    dialogue: Any,
    characters: dict[str, dict[str, Any]],
    report: dict[str, Any],
) -> None:
    errors = report["errors"]
    warnings = report["warnings"]
    if not isinstance(dialogue, dict):
        errors.append("dialogue must be a JSON object")
        return
    start = dialogue.get("start")
    nodes = dialogue.get("nodes")
    if not nonempty_string(start):
        errors.append("dialogue start must be a non-empty string")
    if not isinstance(nodes, dict) or not nodes:
        errors.append("dialogue nodes must be a non-empty object")
        return
    if start not in nodes:
        errors.append(f"dialogue start target does not exist: {start}")

    edges: dict[str, list[str]] = {node_id: [] for node_id in nodes}
    terminals: list[str] = []
    branch_count = 0
    for node_id, node in nodes.items():
        prefix = f"node {node_id!r}"
        if not nonempty_string(node_id):
            errors.append("dialogue contains an empty node id")
        if not isinstance(node, dict):
            errors.append(f"{prefix} must be an object")
            continue
        speaker = node.get("speaker")
        side = node.get("side")
        if not nonempty_string(speaker):
            errors.append(f"{prefix}.speaker must be a non-empty string")
        elif speaker not in characters:
            errors.append(f"{prefix} uses unknown speaker: {speaker}")
        elif side != characters[speaker].get("side"):
            errors.append(
                f"{prefix}.side does not match archive side for {speaker}: "
                f"{characters[speaker].get('side')}"
            )
        if side not in SIDES:
            errors.append(f"{prefix}.side must be left or right")
        if not nonempty_string(node.get("text")):
            errors.append(f"{prefix}.text must be a non-empty string")

        action = node.get("portrait_action")
        if action is not None:
            if not nonempty_string(action):
                errors.append(f"{prefix}.portrait_action must be non-empty when present")
            elif nonempty_string(speaker) and speaker in characters:
                declared = characters[speaker].get("actions")
                if declared is None:
                    warnings.append(
                        f"{prefix} action {action!r} cannot be confirmed because {speaker} "
                        "has no readable portrait manifest"
                    )
                elif action not in declared:
                    errors.append(
                        f"{prefix} action {action!r} is not declared for {speaker}"
                    )

        has_next = "next" in node
        has_choices = "choices" in node
        if has_next and has_choices:
            errors.append(f"{prefix} must not contain both next and choices")
        elif has_next:
            target = node.get("next")
            if not nonempty_string(target):
                errors.append(f"{prefix}.next must be a non-empty node id")
            else:
                edges[node_id].append(target)
                if target not in nodes:
                    errors.append(f"{prefix}.next references missing node: {target}")
        elif has_choices:
            choices = node.get("choices")
            branch_count += 1
            if not isinstance(choices, list) or len(choices) < 2:
                errors.append(f"{prefix}.choices must contain at least two choices")
            else:
                labels: set[str] = set()
                for index, choice in enumerate(choices):
                    choice_prefix = f"{prefix}.choices[{index}]"
                    if not isinstance(choice, dict):
                        errors.append(f"{choice_prefix} must be an object")
                        continue
                    label = choice.get("label")
                    target = choice.get("next")
                    if not nonempty_string(label):
                        errors.append(f"{choice_prefix}.label must be non-empty")
                    elif label in labels:
                        errors.append(f"{prefix} contains duplicate choice label: {label}")
                    else:
                        labels.add(label)
                    if not nonempty_string(target):
                        errors.append(f"{choice_prefix}.next must be a non-empty node id")
                    else:
                        edges[node_id].append(target)
                        if target not in nodes:
                            errors.append(
                                f"{choice_prefix}.next references missing node: {target}"
                            )
        else:
            terminals.append(node_id)

    reachable: set[str] = set()
    if start in nodes:
        stack = [start]
        while stack:
            current = stack.pop()
            if current in reachable:
                continue
            reachable.add(current)
            stack.extend(target for target in edges.get(current, []) if target in nodes)
    unreachable = sorted(set(nodes) - reachable)
    if unreachable:
        errors.append("unreachable dialogue nodes: " + ", ".join(unreachable))

    colors: dict[str, int] = {}
    loop_detected = False

    def visit(node_id: str) -> None:
        nonlocal loop_detected
        colors[node_id] = 1
        for target in edges.get(node_id, []):
            if target not in reachable:
                continue
            if colors.get(target, 0) == 1:
                loop_detected = True
            elif colors.get(target, 0) == 0:
                visit(target)
        colors[node_id] = 2

    if start in reachable:
        visit(start)
    reachable_terminals = sorted(set(terminals) & reachable)
    if not reachable_terminals and not loop_detected and start in nodes:
        errors.append("reachable dialogue graph has neither a terminal nor a loop")

    report["graph"] = {
        "node_count": len(nodes),
        "reachable_count": len(reachable),
        "branch_node_count": branch_count,
        "terminal_count": len(reachable_terminals),
        "terminals": reachable_terminals,
        "loop_detected": loop_detected,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate dialogue graph, archive metadata, assets, actions, and hashes."
    )
    parser.add_argument("--dialogue", required=True, type=Path)
    parser.add_argument("--archive-entry", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    dialogue_path = args.dialogue.expanduser().resolve()
    archive_path = args.archive_entry.expanduser().resolve()
    report: dict[str, Any] = {
        "status": "fail",
        "errors": [],
        "warnings": [],
        "hashes": {},
    }

    for label, path in (("dialogue", dialogue_path), ("archive entry", archive_path)):
        if not path.is_file():
            report["errors"].append(f"{label} file is missing: {path}")
    if not report["errors"]:
        try:
            dialogue = load_json(dialogue_path)
            archive = load_json(archive_path)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            report["errors"].append(f"unable to read input JSON: {exc}")
        else:
            add_asset_hash(report, "dialogue", dialogue_path)
            add_asset_hash(report, "archive_entry", archive_path)
            characters, _ = validate_archive(
                archive, archive_path, dialogue_path, report
            )
            validate_dialogue(dialogue, characters, report)

    report["status"] = "pass" if not report["errors"] else "fail"
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.report:
        report_path = args.report.expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(rendered, encoding="utf-8")
    sys.stdout.write(rendered)
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
