"""
Ultron Extensible Signal Analyzer
Implements an Open/Closed Principle (OCP) compliant emotion and stress calculation suite.
Individual stress indicators inherit from BaseEmotionSignal and are compiled dynamically.
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional

class BaseEmotionSignal(ABC):
    def __init__(self, weight: float) -> None:
        self.weight = weight

    @abstractmethod
    def evaluate(self, **kwargs) -> float:
        """Evaluates signal contribution. Returns a value normalized between 0.0 and 1.0."""
        pass

# --- Concrete Signals (OCP Compliant implementations) ---

class CompileErrorSignal(BaseEmotionSignal):
    def __init__(self) -> None:
        super().__init__(weight=0.3)

    def evaluate(self, **kwargs) -> float:
        consecutive_errors = kwargs.get("consecutive_errors", 0)
        # Max 4 errors maps to 1.0
        return min(1.0, consecutive_errors / 4.0)

class LateNightSignal(BaseEmotionSignal):
    def __init__(self) -> None:
        super().__init__(weight=0.2)

    def evaluate(self, **kwargs) -> float:
        current_hour = kwargs.get("current_hour", 12)
        if current_hour >= 23:  # 11 PM to Midnight
            return 0.5 + ((current_hour - 23) * 0.16)
        elif current_hour < 4:  # Midnight to 4 AM
            return 1.0 - (current_hour * 0.25)
        return 0.0

class DeleteRatioSignal(BaseEmotionSignal):
    def __init__(self) -> None:
        super().__init__(weight=0.2)

    def evaluate(self, **kwargs) -> float:
        delete_ratio = kwargs.get("delete_ratio", 0.0)
        return min(1.0, delete_ratio)

class SentimentSignal(BaseEmotionSignal):
    def __init__(self) -> None:
        super().__init__(weight=0.3)
        self._negative_keywords = [
            "hate", "broken", "impossible", "give up", "nothing works",
            "stupid", "annoying", "garbage", "trash", "slow", "fail", "error", "crash"
        ]

    def evaluate(self, **kwargs) -> float:
        user_prompt = kwargs.get("user_prompt", "").lower()
        matched_count = sum(1 for word in self._negative_keywords if word in user_prompt)
        # 3+ negative keywords yields maximum score of 1.0
        return min(1.0, matched_count / 3.0)

# --- Central Analyzer ---

class SignalAnalyzer:
    def __init__(self) -> None:
        # Dictionary of registered signals
        self._signals: Dict[str, BaseEmotionSignal] = {
            "compile_errors": CompileErrorSignal(),
            "late_night": LateNightSignal(),
            "delete_ratio": DeleteRatioSignal(),
            "sentiment": SentimentSignal()
        }

    def register_signal(self, name: str, signal: BaseEmotionSignal) -> None:
        """Register a new emotional indicator dynamically (OCP compliant)."""
        self._signals[name] = signal

    def calculate_stress_score(
        self,
        user_prompt: str,
        consecutive_errors: int,
        current_hour: int,
        delete_ratio: float
    ) -> float:
        """
        Calculates stress score dynamically by summing registered signals.
        Returns a float normalized between 0.0 and 1.0.
        """
        payload = {
            "user_prompt": user_prompt,
            "consecutive_errors": consecutive_errors,
            "current_hour": current_hour,
            "delete_ratio": delete_ratio
        }

        total_weight = sum(signal.weight for signal in self._signals.values())
        if total_weight == 0:
            return 0.0

        weighted_score = 0.0
        for signal in self._signals.values():
            contribution = signal.evaluate(**payload)
            weighted_score += signal.weight * contribution

        # Normalize score against total combined weights
        return float(max(0.0, min(1.0, weighted_score / total_weight)))


# ---------------------------------------------------------------------------
# Cycle 1 PH 1.3: real stress records, so care can arrive ONCE — gently.
# Only REAL inputs are recorded (the prompt itself and the machine clock);
# unknown signals (compile errors, delete ratio) simply contribute zero.
# ---------------------------------------------------------------------------

STRESS_RECORD_THRESHOLD = 0.35  # no single signal can reach this alone (max single = 0.30)
STRESS_RECORD_COOLDOWN_MINUTES = 120
STRESS_RECORD_LIMIT = 10        # bounded history
STRESS_SURFACE_WINDOW_HOURS = 6  # a care line older than this is stale; skip


def _stress_state_path():
    from backend.app.runtime_paths import runtime_data_path

    return runtime_data_path("stress_signals.json")


def _stress_kinds(analyzer: SignalAnalyzer, payload: dict) -> list[str]:
    """Which signals actually contributed (for choosing the right care words)."""
    names = {
        "compile_errors": "errors",
        "late_night": "late_night",
        "delete_ratio": "deletes",
        "sentiment": "frustration",
    }
    kinds = []
    for name, kind in names.items():
        signal = analyzer._signals.get(name)
        try:
            if signal is not None and signal.evaluate(**payload) > 0.0:
                kinds.append(kind)
        except Exception:
            continue
    return kinds


def record_turn_stress(
    user_prompt: str,
    consecutive_errors: int = 0,
    delete_ratio: float = 0.0,
    now=None,
) -> Optional[dict]:
    """Score one chat turn; persist a bounded record when it is genuinely high.

    Returns the saved record, or None under threshold / cooldown / any error.
    Never raises — the chat path must never break because of this.
    """
    import datetime as _dt
    import json
    import os

    try:
        now = now or _dt.datetime.now().astimezone()
        analyzer = SignalAnalyzer()
        hour = now.hour
        score = analyzer.calculate_stress_score(
            user_prompt=str(user_prompt or ""),
            consecutive_errors=int(consecutive_errors),
            current_hour=int(hour),
            delete_ratio=float(delete_ratio),
        )
        if score < STRESS_RECORD_THRESHOLD:
            return None
        payload = {
            "user_prompt": str(user_prompt or ""),
            "consecutive_errors": int(consecutive_errors),
            "current_hour": int(hour),
            "delete_ratio": float(delete_ratio),
        }
        record = {
            "id": now.isoformat(),
            "at": now.isoformat(),
            "score": round(float(score), 3),
            "kinds": _stress_kinds(analyzer, payload),
        }
        path = _stress_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        state = {}
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(state, dict):
                state = {}
        except (OSError, ValueError):
            state = {}
        records = state.get("records") if isinstance(state.get("records"), list) else []
        if records:
            try:
                last_at = _dt.datetime.fromisoformat(str(records[-1].get("at")))
                minutes = (now - last_at).total_seconds() / 60
                if 0 <= minutes < STRESS_RECORD_COOLDOWN_MINUTES:
                    return None
            except ValueError:
                pass
        records.append(record)
        state["records"] = records[-STRESS_RECORD_LIMIT:]
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state), encoding="utf-8")
        os.replace(tmp, path)
        return record
    except Exception:
        return None


def latest_unsurfaced_stress(now=None) -> Optional[dict]:
    """The newest stress record still inside its surface window (or None).

    'Surfaced once' itself is guarded by the proactive spoken-once state —
    a single source of truth, exactly like the other spoken moments.
    """
    import datetime as _dt
    import json

    try:
        now = now or _dt.datetime.now().astimezone()
        records = json.loads(_stress_state_path().read_text(encoding="utf-8")).get("records") or []
        if not records:
            return None
        record = records[-1]
        at = _dt.datetime.fromisoformat(str(record.get("at"))).astimezone()
        hours = (now - at).total_seconds() / 3600
        if not 0 <= hours <= STRESS_SURFACE_WINDOW_HOURS:
            return None
        return record
    except Exception:
        return None
