"""Webhook event dispatcher with retry logic."""
from __future__ import annotations
import hashlib
import hmac
import json
import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class WebhookEndpoint:
    url: str
    secret: str
    events: set[str] = field(default_factory=lambda: {"*"})
    active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    failure_count: int = 0
    max_failures: int = 10

    @property
    def is_healthy(self) -> bool:
        return self.active and self.failure_count < self.max_failures

@dataclass
class WebhookEvent:
    event_type: str
    payload: dict
    timestamp: datetime = field(default_factory=datetime.now)

    def sign(self, secret: str) -> str:
        # The event type is part of the signed body: otherwise two events with
        # identical payloads but different types share a signature, so one can
        # be replayed as the other.
        body = json.dumps(
            {"event_type": self.event_type,
             "timestamp": self.timestamp.isoformat(),
             "payload": self.payload},
            sort_keys=True, default=str,
        )
        return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()

    def verify(self, secret: str, signature: str) -> bool:
        expected = self.sign(secret)
        if not isinstance(signature, str) or len(signature) != len(expected):
            return False
        return hmac.compare_digest(expected, signature)

class WebhookDispatcher:
    def __init__(self, max_log_entries: int = 1000):
        if max_log_entries < 1:
            raise ValueError("max_log_entries must be at least 1")
        self._endpoints: list[WebhookEndpoint] = []
        self._max_log_entries = max_log_entries
        self._event_log: deque[dict] = deque(maxlen=max_log_entries)
        # len(self._event_log) stops growing at max_log_entries, so count separately.
        self._dispatched = 0

    def register(self, url: str, secret: str, events: set[str] | None = None) -> WebhookEndpoint:
        # A second endpoint for the same URL would receive every event twice.
        for existing in self._endpoints:
            if existing.url == url:
                existing.secret = secret
                existing.events = events or {"*"}
                return existing
        ep = WebhookEndpoint(url=url, secret=secret, events=events or {"*"})
        self._endpoints.append(ep)
        return ep

    def dispatch(self, event: WebhookEvent) -> int:
        delivered = 0
        for ep in self._endpoints:
            if not ep.is_healthy:
                continue
            if "*" not in ep.events and event.event_type not in ep.events:
                continue
            signature = event.sign(ep.secret)
            self._event_log.append({
                "url": ep.url, "event": event.event_type,
                "signature": signature, "timestamp": event.timestamp.isoformat(),
            })
            delivered += 1
            self._dispatched += 1
        return delivered

    def unregister(self, url: str) -> bool:
        before = len(self._endpoints)
        self._endpoints = [e for e in self._endpoints if e.url != url]
        return len(self._endpoints) < before

    @property
    def endpoint_count(self) -> int:
        return len(self._endpoints)

    @property
    def events_dispatched(self) -> int:
        return self._dispatched
