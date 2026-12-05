"""Reserve a paid narration once and attach only inspected, authorised recordings."""
from contextlib import contextmanager
from http.client import HTTPException
import json
import os
from pathlib import Path
import secrets
import shutil
from tempfile import gettempdir, TemporaryDirectory

try:
    import fcntl
except ImportError:
    fcntl = None

import footage
import narrate
import production
import session
from studio import editorial, fields, require


def _key(plan):
    require(plan["mode"] == "narrated", "Only newly narrated reels can purchase a take")
    locks = plan.get("locks", {})
    require(isinstance(locks, dict), "Approve a voice_id and model")
    fields(locks, "voice_id", "model")
    require(locks.get("provider", "elevenlabs") == "elevenlabs", "Unsupported narration provider")
    require(not {"voice_settings", "performance", "speed", "settings"}.intersection(locks),
            "Custom performance settings are unsupported by this narrator")
    number = locks.get("take_number", 1)
    require(type(number) is int and number > 0, "Approve a positive take_number")
    text = plan["script"]
    require(text and text == text.strip() and not text.startswith("\ufeff") and "\r" not in text,
            "Approve plain narration without a BOM, surrounding whitespace or carriage returns")
    return session.digest(["elevenlabs", text, locks["voice_id"], locks["model"], "mp3_44100_128", number])


def _history(s, reel):
    rows = {}
    for event in s.events(reel):
        kind, data = event["kind"], event["data"]
        if kind == "take_reserved":
            rows[data["reservation"]] = dict(data, status="pending", event=event["id"])
        elif kind == "take_rejected" and "reservation" in data:
            rows[data["reservation"]]["status"] = "discarded"
        elif kind in ("take_receipt", "take_reconciled"):
            rows[data["reservation"]].update(data)
    return rows


def _guard(s, reel):
    # Store no voice, script, provider record, workspace path or branch ID here.
    scope = session.digest([str(s.base_root), s.creator, s.series, reel])
    return Path(gettempdir()) / ("reels-pending-" + scope)


def _marker(s, reel):
    if s.mode == "temporary":
        guard = _guard(s, reel)
        try:
            return next((path.name for path in guard.iterdir()), None)
        except FileNotFoundError:
            return None


def _hold(s, reel, token):
    if s.mode == "temporary":
        # Rename a non-empty directory so two temporary branches cannot both win.
        guard = _guard(s, reel)
        with TemporaryDirectory(dir=guard.parent) as tmp:
            stage = Path(tmp) / "guard"
            stage.mkdir(mode=0o700)
            (stage / token).touch(mode=0o600)
            try:
                stage.rename(guard)
            except OSError:
                raise ValueError("Reconcile the outstanding temporary reservation first") from None


def _release(s, reel, token):
    if s.mode == "temporary" and _marker(s, reel) == token:
        guard = _guard(s, reel)
        (guard / token).unlink(missing_ok=True)
        try:
            guard.rmdir()
        except OSError:
            pass  # A new branch can already have claimed the empty directory.


def pending(s, reel):
    """Return the one opaque unresolved reservation, including after a temporary purge."""
    session.check_access(s)
    if s.mode == "temporary":
        return _marker(s, reel)
    return next((k for k, row in _history(s, reel).items() if row["status"] == "pending"), None)


def _current(s, reel, token):
    plan = s.approved(reel)
    row = _history(s, reel)[token]
    require(row["key"] == _key(plan) and row["status"] in ("pending", "ready"),
            "This reservation no longer matches the approved take")
    if row["status"] == "pending":
        cancel = s.latest(reel, "cancel")
        require(not cancel or cancel["id"] < row["event"], "Cancelled take. Reconcile the reservation")
        require(pending(s, reel) == token, "Reconcile the current reservation first")
    return plan, row


def _files(folder):
    source = folder / "voiceover.mp3"
    alignment = folder / "alignment.json"
    return dict(source=str(source), alignment=str(alignment), digest=footage.digest_file(source),
                alignment_digest=footage.digest_file(alignment))


def _selected(s, reel, plan):
    key = _key(plan)
    row = next((r for r in reversed(list(_history(s, reel).values())) if r["key"] == key), None)
    require(row and row["status"] == "ready", "Synthesize or reconcile the approved take first")
    return row


def check_rejected(s, reel, digest):
    require(not any(e["kind"] == "take_rejected" and e["data"]["digest"] == digest
                    for e in s.events(reel)), "The creator rejected this recording. Choose a different take")


def reject(s, reel, reason):
    """Record a creator's rejection of the exact approved recording on this reel."""
    fields(dict(reason=reason), "reason")
    with session.transaction(s.db):
        plan = s.approved(reel)
        data = dict(reason=reason)
        if plan["mode"] == "supplied":
            digest = plan.get("locks", {}).get("take")
            require(isinstance(digest, str) and len(digest) == 64 and
                    all(c in "0123456789abcdef" for c in digest), "Choose a locked supplied recording")
        else:
            row = _selected(s, reel, plan)
            digest = row["take"]["digest"]
            data["reservation"] = row["reservation"]
        check_rejected(s, reel, digest)
        s.add(reel, "take_rejected", dict(data, digest=digest))
        return dict(rejected=digest)


def resolve(s, reel, plan):
    """Bind the compositor to a completed receipt for the approved narrator and copy."""
    require(editorial(plan) == editorial(s.approved(reel)), "Refresh the approved narration")
    row = _selected(s, reel, plan)
    check_rejected(s, reel, row["take"]["digest"])
    take = _files(s.root / "takes" / row["reservation"])
    require(take == row["take"], "Recording or alignment changed. Restore the exact receipted take")
    return take


@contextmanager
def _idle(s, reel):
    """Prevent manual clearance during a live request. Process death drops the lock."""
    if s.mode == "temporary":
        marker = _marker(s, reel)
        if not marker:  # A replay of an already settled operation has no guard to lock.
            yield
            return
        handle = (_guard(s, reel) / marker).open("rb")
    else:
        scope = session.digest([s.creator, s.series, reel])
        handle = (s.root / ("take-" + scope + ".lock")).open("a")
    with handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Narration is running. Wait before attempting to reconcile it.") from None
        yield


def _settle(s, reel, data, expected, op):
    fields(data, "reservation", "evidence")
    token = data["reservation"]
    require(data.get("outcome") in ("not_charged", "discarded"), "Check the provider outcome")

    def close():
        require(token == pending(s, reel), "Check the outstanding reservation ID")
        row = _history(s, reel).get(token)
        if row:
            require(row["status"] == "pending", "Already reconciled")
            s.add(reel, "take_reconciled", dict(reservation=token, status=data["outcome"],
                                               evidence=session.digest(data["evidence"])))
        return dict(reservation=token, outcome=data["outcome"])
    with _idle(s, reel):
        result = session.transact(s, reel, expected, op, data, close)
        _release(s, reel, token)
    return result


def perform(s, reel, data, expected, op):
    """The successful reservation callback alone may contact the provider."""
    require(fcntl, "Run narration on a POSIX host with fcntl.flock")
    require(not s.db.in_transaction, "Run narration outside the project transaction")
    require(s.mode in ("production", "temporary"), "Paid narration is disabled in rehearsals and studies")
    require(data["action"] in ("synthesize", "reconcile"), "Unknown narration action")
    recover = data["action"] == "reconcile"
    if recover:
        if data.get("outcome") != "recovered":
            return _settle(s, reel, data, expected, op)
        fields(data, "reservation", "evidence", "source", "alignment")
    else:
        require(set(data) == {"action"}, "Use only the approved narration settings")
    api_key = os.getenv("ELEVENLABS_API_KEY")
    owner = False

    def reserve():
        nonlocal owner
        key = _key(s.approved(reel))
        rows = _history(s, reel)
        if recover:
            token = data["reservation"]
            require(token in rows and token == pending(s, reel), "Check the pending reservation ID")
            _current(s, reel, token)
            return token
        for token, row in reversed(list(rows.items())):
            if row["key"] == key:
                require(row["status"] != "discarded", "Approve a different take_number for a new recording")
                if row["status"] != "not_charged":
                    return token
                break
        unfinished = pending(s, reel)
        require(not unfinished, f"Reconcile reservation {unfinished} before another purchase")
        require(api_key and api_key.strip(), "Configure ELEVENLABS_API_KEY to record the approved take")
        require(shutil.which("ffprobe"), "Install ffprobe before requesting a take")
        token = secrets.token_hex(16)
        s.add(reel, "take_reserved", dict(reservation=token, key=key, approval=s.latest(reel, "approve")["id"]))
        _hold(s, reel, token)
        owner = True
        return token

    token = session.transact(s, reel, expected, op, data, reserve)
    plan, row = _current(s, reel, token)
    target = s.root / "takes" / token
    if row["status"] == "ready":
        _release(s, reel, token)
        return dict(reservation=token, take=resolve(s, reel, plan))

    message = f"Reconcile reservation {token} against provider history before any new purchase"
    require(owner or recover or target.is_dir(), message)
    target.parent.mkdir(exist_ok=True)
    with _idle(s, reel), TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "recording"
        if target.is_dir():
            # A crash between atomic publication and the SQLite commit leaves a sealed pair.
            stage = target
        elif recover:
            stage.mkdir()
            for field, name in (("source", "voiceover.mp3"), ("alignment", "alignment.json")):
                with (stage / name).open("xb") as sink:
                    footage.digest_file(data[field], sink)
        else:
            script = Path(tmp) / "script.txt"
            script.write_text(plan["script"], encoding="utf-8")
            locks = plan["locks"]
            _current(s, reel, token)
            try:
                narrate.narrate(script, locks["voice_id"], stage, locks["model"], api_key)
            except (OSError, HTTPException, ValueError, TypeError, KeyError):
                raise ValueError(message) from None

        take = _files(stage)
        production._performance(take, plan["script"], 3600)
        take.update(source=str(target / "voiceover.mp3"), alignment=str(target / "alignment.json"))
        seal = stage / "receipt.json"
        receipt = dict(reservation=token, key=row["key"], status="ready", take=take)
        if stage == target:
            require(json.loads(seal.read_text()) == receipt, "Restore the original recording and alignment")
        else:
            seal.write_text(json.dumps(receipt))
        with session.transaction(s.db):
            _, latest = _current(s, reel, token)
            if latest["status"] == "pending":
                check_rejected(s, reel, take["digest"])
                if stage != target:
                    stage.rename(target)
                if recover:
                    receipt["evidence"] = session.digest(data["evidence"])
                s.add(reel, "take_receipt", receipt)
    _release(s, reel, token)
    return dict(reservation=token, take=resolve(s, reel, plan))
