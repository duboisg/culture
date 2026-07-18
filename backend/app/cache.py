from collections import OrderedDict
from threading import Lock
from time import monotonic
from typing import Any


class TTLCache:
    def __init__(self, ttl_seconds: int, max_entries: int = 128) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._entries: OrderedDict[object, tuple[float, Any]] = OrderedDict()
        self._lock = Lock()

    def get(self, key: object) -> Any | None:
        now = monotonic()
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if expires_at <= now:
                del self._entries[key]
                return None
            self._entries.move_to_end(key)
            return value

    def set(self, key: object, value: Any) -> None:
        with self._lock:
            self._entries[key] = (monotonic() + self.ttl_seconds, value)
            self._entries.move_to_end(key)
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)
