from __future__ import annotations

from algopack_bot.core.models import AlertEvent, ContextSnapshot, SignalEvent


class SignalEngine:
    def build_signal(self, alert: AlertEvent, context: ContextSnapshot) -> SignalEvent:
        score = alert.score_hint
        reasons: list[str] = [f"Базовый MegaAlert: {alert.event_type}"]

        if alert.direction == "up":
            reasons.append("Направление сигнала: вверх")
        elif alert.direction == "down":
            reasons.append("Направление сигнала: вниз")
        else:
            reasons.append("Направление не удалось определить точно")
            score -= 5

        if context.orderbook_bias:
            if alert.direction and context.orderbook_bias == alert.direction:
                score += 15
                reasons.append(f"Стакан подтверждает движение: {context.orderbook_details}")
            else:
                score -= 10
                reasons.append(f"Стакан противоречит сигналу: {context.orderbook_details}")

        if context.oi_change_hint:
            if alert.direction and context.oi_change_hint == alert.direction:
                score += 20
                reasons.append(f"FUTOI подтверждает направление: {context.oi_details}")
            else:
                score -= 8
                reasons.append(f"FUTOI не подтверждает направление: {context.oi_details}")

        confidence = self._confidence(score)
        return SignalEvent(
            market=alert.market,
            ticker=alert.ticker,
            event_type=alert.event_type,
            direction=alert.direction,
            event_time=alert.event_time,
            score=max(score, 0),
            confidence=confidence,
            headline=alert.headline,
            reasons=reasons,
            raw=alert.raw,
        )

    @staticmethod
    def _confidence(score: int) -> str:
        if score >= 80:
            return "strong"
        if score >= 60:
            return "working"
        if score >= 40:
            return "weak"
        return "noise"
