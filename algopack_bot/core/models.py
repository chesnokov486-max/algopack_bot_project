from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional


@dataclass
class AlertEvent:
    market: str
    ticker: str
    event_type: str
    event_time: datetime
    direction: Optional[str]
    headline: str
    score_hint: int
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ContextSnapshot:
    market: str
    ticker: str
    orderbook_bias: Optional[str] = None
    orderbook_details: Optional[str] = None
    oi_change_hint: Optional[str] = None
    oi_details: Optional[str] = None


@dataclass
class SignalEvent:
    market: str
    ticker: str
    event_type: str
    direction: Optional[str]
    event_time: datetime
    score: int
    confidence: str
    headline: str
    reasons: list[str]
    raw: Dict[str, Any] = field(default_factory=dict)
