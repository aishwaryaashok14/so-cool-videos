"""Capture local, selected evidence. Keep the latest record per scoped ID."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import footage


STILLS = {"drawing", "screenshot", "moodboard", "image"}
CLIPS = {"clip", "video"}
SOUND = {"recording", "audio"}
FALLBACK = "Use another permitted source or mark the shot as planned."


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _inside(anchor, limits):
    """Restrict an observation to its source selection, inheriting omitted dimensions."""
    _require(isinstance(anchor, dict) and anchor.keys() <= limits.keys(), "Unsupported source anchor")
    result = dict(limits)
    for key, coords in anchor.items():
        bounds = limits[key]
        _require(isinstance(coords, list) and len(coords) == len(bounds) and all(map(_number, coords)),
                 f"Invalid {key} coordinates")
        if key == "crop":
            x, y, w, h = coords
            left, top, width, height = bounds
            ok = (all(type(n) is int for n in coords) and w > 0 and h > 0
                  and left <= x and top <= y and x+w <= left+width and y+h <= top+height)
        else:
            a, b = coords
            ok = bounds[0] <= a <= b <= bounds[1]
            ok &= a < b if key == "interval" else all(type(n) is int for n in coords)
        _require(ok, f"{key} outside the permitted selection")
        result[key] = list(coords)
    return result


def _observe(item, anchor):
    _require(isinstance(item, dict) and all(isinstance(item.get(k), str) and item[k].strip()
                                            for k in ("property", "value")), "Name the observed property and value")
    confidence = item.get("confidence")
    _require(_number(confidence) and 0 <= confidence <= 1, "Confidence must be between 0 and 1")
    return dict(property=item["property"], value=item["value"], confidence=confidence,
                anchor=_inside(item.get("anchor", {}), anchor), provenance="host")


def _gap(base, reason):
    return dict(base, status="gap", reason=reason, fallback=FALLBACK)


def _analyse(path, kind):
    if kind == "note":
        with footage.open_local(path) as src:
            data = src.read(2**20 + 1)
        _require(len(data) <= 2**20 and b"\x00" not in data, "Select a UTF-8 note up to 1 MiB")
        lines = data.decode("utf-8-sig").splitlines()
        _require(lines, "Empty note")
        return hashlib.sha256(data).hexdigest(), {"line_count":len(lines)}, {"lines":[1, len(lines)]}, lines
    info = footage.probe(path, decode=True)
    digest = info.pop("digest")
    info.pop("path")
    limits = {}
    if kind in STILLS | CLIPS:
        _require(info["video"] and info["width"] and info["height"], "No usable picture")
        still = info["format"] in ("png_pipe", "jpeg_pipe", "webp_pipe")
        _require(still == (kind in STILLS), "Select the correct still or clip type")
        limits["crop"] = [0, 0, info["width"], info["height"]]
    if kind in SOUND:
        _require(info["audio"], "No usable recording")
    if kind in CLIPS | SOUND:
        end = (info["audio_seconds"] or info["seconds"]) if kind in SOUND else info["seconds"]
        _require(_number(end) and end > 0, "No usable source duration")
        limits["interval"] = [0, end]
    return digest, info, limits, None


def capture(spec):
    """A bad selection is a validation error. Unavailable material is a recoverable gap."""
    _require(isinstance(spec, dict), "Expected a source selection")
    kind = spec.get("kind")
    _require(kind in STILLS | CLIPS | SOUND | {"note"}, "Unsupported material kind")
    _require(isinstance(spec.get("id"), str) and spec["id"].strip(), "Name this source")
    permission = spec.get("permission", "unknown")
    base = dict(id=spec["id"], scope=spec.get("scope"), kind=kind, permission=permission,
                external_analysis=False)
    if permission not in ("reference", "produce"):
        return _gap(base, "Permission revoked" if permission == "revoked" else "Missing source permission")
    if not spec.get("path"):
        return _gap(base, "Select a local source")
    path = Path(spec["path"]).absolute()
    base["path"] = str(path)
    try:
        digest, properties, limits, lines = _analyse(path, kind)
    except (ValueError, OSError) as exc:
        return _gap(base, f"Local analysis failed: {exc}")
    anchor = _inside(spec.get("anchor", {}), limits)
    if lines is not None:
        first, last = anchor["lines"]
        properties["excerpt"] = "\n".join(lines[first-1:last])
    observations = [_observe(item, anchor) for item in spec.get("observations", [])]
    record=dict(base, status="available", digest=digest, anchor=anchor, properties=properties,
                provenance="local", confidence=1.0, observations=observations)
    if spec.get("measure") is True and kind in STILLS | CLIPS:
        import visual
        try:
            record["visual"]=visual.selection(record)
        except (ValueError,OSError):
            record["visual"]={"unavailable":True}
    return record


def validate(record, use="reference", scope=None):
    """Use the current record from the scoped store, never a receipt as proof of rights."""
    _require(scope is None or scope == record.get("scope"), "Material is outside this scope")
    _require(record.get("status") == "available", record.get("reason", "Unavailable material"))
    _require(use in ("reference", "produce") and record.get("permission") in (use, "produce"),
             "Missing permission for this use")
    try:
        digest = footage.digest_file(record["path"])
    except OSError as exc:
        raise ValueError("Source missing. Relink the identical file or select a replacement") from exc
    _require(record.get("digest") == digest, "Source changed. Inspect the new material before reuse")
    return record


def validate_shot(record, shot, scope=None):
    validate(record, "produce", scope)
    _require(record["kind"] in CLIPS and str(Path(shot["source"]).absolute()) == record["path"],
             "Shot does not match the selected clip")
    _require(shot.get("digest", record["digest"]) == record["digest"], "Shot source changed")
    _inside({"interval":[shot["in"], shot["out"]]}, record["anchor"])
    _require(record["anchor"]["crop"] == [0,0,record["properties"]["width"],record["properties"]["height"]],
             "Export a permitted crop before using this clip")
    return dict(shot, digest=record["digest"])


def current(records, scope=None):
    """Collapse a chronological selection history before touching any files."""
    latest = {}
    for record in records:
        if scope is None or record.get("scope") == scope:
            key = json.dumps(record.get("scope"), sort_keys=True), record["id"]
            latest[key] = record
    return list(latest.values())


def evidence(records, scope=None, excluded=()):
    """Filter against current creator decisions without turning a reference into a rule."""
    def pair(item):
        return tuple(" ".join(item[k].casefold().split()) for k in ("property", "value"))
    rejected = {pair(item) for item in excluded}
    available, gaps = [], []
    for record in current(records, scope):
        try:
            validate(record, scope=scope)
            observations = [item for item in record["observations"] if pair(item) not in rejected]
            available.append(dict(record, observations=observations))
        except ValueError as exc:
            gaps.append(_gap(dict(id=record["id"],kind=record["kind"]), str(exc)))
    return dict(available=available, gaps=gaps)


def relink(record, path):
    return validate(dict(record, path=str(Path(path).absolute())))


def revoke(record):
    return _gap(dict(id=record["id"], kind=record["kind"], scope=record.get("scope"),
                     permission="revoked", external_analysis=False), "Permission revoked")


def _identity(record):
    data = {k:v for k,v in record.items() if k != "path"}
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def derivative(record, path, use="reference"):
    validate(record, use)
    return dict(id=record["id"], source=_identity(record), use=use, path=str(Path(path).absolute()),
                digest=footage.digest_file(path))


def validate_derivative(record, receipt, scope=None):
    validate(record, receipt["use"], scope)
    _require(_identity(record) == receipt["source"], "Stale derivative. Rebuild from the current selection")
    _require(footage.digest_file(receipt["path"]) == receipt["digest"], "Derivative changed")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("capture", "validate", "relink", "revoke", "evidence", "derivative", "validate-derivative"):
        command = sub.add_parser(action)
        command.add_argument("input", type=Path, help="JSON selection, current record or list for evidence")
        if action in ("relink", "derivative", "validate-derivative"):
            command.add_argument("path", type=Path)
        if action in ("validate", "derivative"):
            command.add_argument("--use", choices=["reference", "produce"], default="reference")
        if action == "evidence":
            command.add_argument("--scope")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        actions = {"capture":lambda: capture(data), "validate":lambda: validate(data, args.use),
                   "relink":lambda: relink(data, args.path), "revoke":lambda: revoke(data),
                   "evidence":lambda: evidence(data, args.scope), "derivative":lambda: derivative(data, args.path, args.use),
                   "validate-derivative":lambda: validate_derivative(data, json.loads(args.path.read_text(encoding="utf-8")))}
        print(json.dumps(actions[args.action](), indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, TypeError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
