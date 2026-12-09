# fallback_model.py
# Author: Sharath Srinivasan


class FallbackModel:
    """Try the primary model first, and fall back to the backup model if it fails or returns nothing."""

    def __init__(self, primary, backup):
        self.primary = primary
        self.backup = backup

    def decide(self, instructions, history, tools):
        """Return the primary model's decision, or the backup's if the primary errors or is silent."""
        try:
            decision = self.primary.decide(instructions, history, tools)
        except Exception:  # noqa: BLE001
            return self.backup.decide(instructions, history, tools)

        if not isinstance(decision, dict) or (
            not decision.get("text") and not decision.get("tool")
        ):
            return self.backup.decide(instructions, history, tools)

        return decision
