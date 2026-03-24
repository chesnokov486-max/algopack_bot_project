from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime


@dataclass
class SignalEvent:
    ticker: str
    signal_type: str
    direction: str
    score: float
    confidence: str
    message: str
    event_time: datetime
    reasons: list[str]
    market: str
    raw_payload: dict
    fingerprint: str


class SignalEngine:
    def build_signal(self, alert, context) -> SignalEvent:
        score = 40.0
        reasons: list[str] = []

        alert_type = (alert.event_type or "").lower()

        # Базовая оценка по типу alert
        if "99_9_pctl" in alert_type:
            score += 25
            reasons.append("экстремальный перцентильный сигнал")
        elif "high" in alert_type or "low" in alert_type:
            score += 18
            reasons.append("выход к экстремуму")
        elif "change" in alert_type:
            score += 15
            reasons.append("аномальное изменение показателя")

        # Направление / объём
        if "vol_b" in alert_type or "bid" in alert_type:
            score += 10
            reasons.append("давление покупателей")
        if "vol_s" in alert_type or "ask" in alert_type:
            score += 10
            reasons.append("давление продавцов")
        if "oi_" in alert_type:
            score += 12
            reasons.append("аномалия по открытому интересу")

        # Сила отклонения value vs threshold
        if alert.value is not None and alert.threshold is not None:
            try:
                diff = abs(alert.value - alert.threshold)
                base = abs(alert.threshold) if abs(alert.threshold) > 1e-9 else 1.0
                rel = diff / base

                if rel >= 0.20:
                    score += 15
                    reasons.append("сильное превышение порога")
                elif rel >= 0.05:
                    score += 8
                    reasons.append("умеренное превышение порога")
            except Exception:
                pass

        # Контекст из obstats/futoi, если есть
        if context is not None:
            imbalance = getattr(context, "imbalance_val", None)
            if imbalance is not None:
                if alert.direction == "up" and imbalance > 0.10:
                    score += 8
                    reasons.append("стакан подтверждает рост")
                elif alert.direction == "down" and imbalance < -0.10:
                    score += 8
                    reasons.append("стакан подтверждает снижение")

            oi_bias = getattr(context, "oi_bias", None)
            if oi_bias:
                score += 5
                reasons.append(f"подтверждение FUTOI: {oi_bias}")

        # Ограничение диапазона
        score = max(0.0, min(score, 100.0))

        if score >= 80:
            confidence = "high"
        elif score >= 60:
            confidence = "medium"
        else:
            confidence = "low"

        message = self._build_message(alert, score, confidence, reasons)

        return SignalEvent(
            ticker=alert.ticker,
            signal_type=alert.event_type,
            direction=alert.direction,
            score=score,
            confidence=confidence,
            message=message,
            event_time=alert.event_time,
            reasons=reasons,
            market=alert.market,
            raw_payload=alert.raw_payload,
            fingerprint=self._build_fingerprint(alert),
        )

    def _build_message(self, alert, score: float, confidence: str, reasons: list[str]) -> str:
        value_part = f"value={alert.value}" if alert.value is not None else "value=?"
        threshold_part = (
            f"threshold={alert.threshold}" if alert.threshold is not None else "threshold=?"
        )

        reasons_text = "; ".join(reasons) if reasons else "без доп. подтверждений"

        return (
            f"[{alert.market.upper()}] {alert.ticker} | t={alert.event_time_label} | {alert.event_type} | "
            f"dir={alert.direction} | score={score:.0f} | {confidence}\n"
            f"{value_part}, {threshold_part}\n"
            f"{reasons_text}"
        )

    def build_batch_message(self, market: str, ticker: str, signals: list[SignalEvent]) -> str:
        ordered = sorted(signals, key=lambda item: item.event_time)
        first_time = ordered[0].event_time.strftime("%Y-%m-%d %H:%M:%S")
        last_time = ordered[-1].event_time.strftime("%Y-%m-%d %H:%M:%S")

        lines = [
            f"[{market.upper()}] {ticker}",
            f"Аномалий за цикл: {len(ordered)}",
            f"Интервал событий: {first_time} .. {last_time}",
            "",
        ]

        for signal in ordered:
            raw_time = signal.raw_payload.get("systime")
            if not raw_time:
                tradedate = signal.raw_payload.get("tradedate")
                tradetime = signal.raw_payload.get("tradetime")
                raw_time = f"{tradedate} {tradetime}".strip() if tradedate and tradetime else ""

            value_text = f"value={signal.raw_payload.get('value')}" if signal.raw_payload.get("value") not in (None, "") else "value=?"
            threshold_text = (
                f"threshold={signal.raw_payload.get('threshold')}"
                if signal.raw_payload.get("threshold") not in (None, "")
                else "threshold=?"
            )
            reasons_text = "; ".join(signal.reasons) if signal.reasons else "без доп. подтверждений"
            time_text = raw_time or signal.event_time.strftime("%Y-%m-%d %H:%M:%S")

            lines.append(
                f"{time_text} | {signal.signal_type} | dir={signal.direction} | "
                f"score={signal.score:.0f} | {signal.confidence}"
            )
            lines.append(f"{value_text}, {threshold_text}")
            lines.append(reasons_text)
            lines.append("")

        return "\n".join(lines).strip()

    def _build_fingerprint(self, alert) -> str:
        payload = {
            "market": alert.market,
            "ticker": alert.ticker,
            "event_type": alert.event_type,
            "direction": alert.direction,
            "event_time_label": alert.event_time_label,
            "event_time": alert.event_time.strftime("%Y-%m-%d %H:%M:%S.%f"),
            "threshold": alert.threshold,
            "value": alert.value,
            "raw_payload": alert.raw_payload,
        }
        serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
