"""Persistent local record of already-solved quiz attempts."""
import json
import os
from pathlib import Path
import tempfile
import threading
import time

from hypersolve.desktop.runtime import DATA_DIR

ATTEMPTS_PATH = DATA_DIR / "solved_attempts.json"
MAX_ENTRIES = 500


class SolvedAttemptStore:
    """Thread-safe atomic JSON store tracking completed quiz attempts across restarts."""

    def __init__(self, path=None):
        self.path = Path(path) if path is not None else ATTEMPTS_PATH
        self._lock = threading.Lock()
        self._entries = self._load()

    def _load(self):
        try:
            if not self.path.exists():
                return {}
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("attempts"), dict):
                return dict(data["attempts"])
        except (OSError, ValueError, TypeError):
            pass
        return {}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if len(self._entries) > MAX_ENTRIES:
            ordered = sorted(
                self._entries.items(),
                key=lambda item: float(item[1].get("updated_at", 0)) if isinstance(item[1], dict) else 0,
                reverse=True,
            )[:MAX_ENTRIES]
            self._entries = dict(ordered)
        payload = json.dumps({"version": 1, "attempts": self._entries}, indent=2)
        tmp_path = None
        try:
            fd, tmp_name = tempfile.mkstemp(prefix=".attempts-", suffix=".tmp", dir=str(self.path.parent))
            tmp_path = Path(tmp_name)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            tmp_path.replace(self.path)
        except Exception:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
            raise

    def is_solved(self, attempt_id, signature=None):
        if not attempt_id:
            return False
        with self._lock:
            entry = self._entries.get(attempt_id)
            if not isinstance(entry, dict):
                return False
            if signature and entry.get("signature") and entry["signature"] != signature:
                return False
            return True

    def mark_solved(self, attempt_id, signature="", total=0):
        if not attempt_id:
            return
        with self._lock:
            self._entries[attempt_id] = {
                "signature": str(signature or ""),
                "total": int(total or 0),
                "updated_at": time.time(),
            }
            try:
                self._save()
            except OSError:
                pass

    def all_ids(self):
        with self._lock:
            return set(self._entries)
