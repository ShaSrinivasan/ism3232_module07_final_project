# keyword_model.py
# Author: Sharath Srinivasan


class KeywordModel:
    """A stand-in model that decides with keyword rules. It needs no AI."""

    def decide(self, instructions, history, tools):
        """Return a reply or a tool request, based on the last message."""
        last = history[-1]
        if last["role"] == "tool":
            return {"text": last["content"]}
        text = last["content"].lower()
        if "schedule" in text:
            return {
                "tool": "look_up_schedule",
                "arguments": {"team_season": last["content"]},
            }
        if "rating" in text or "rated" in text:
            return {
                "tool": "look_up_team_rating",
                "arguments": {"team_season": last["content"]},
            }
        if "hello" in text:
            return {"text": "Hello! How can I help you today?"}
        if "simulate" in text:
            return {
                "text": (
                    "In keyword-only mode, I can look up a team rating or schedule. "
                    "Switch to the Course model (Ollama) to run realignment simulations."
                )
            }
        if "schedule" in text:
            return {
                "tool": "look_up_schedule",
                "arguments": {"team_season": last["content"]},
            }
        return {
            "text": (
                "In keyword-only mode, I can look up a team rating or schedule. "
                "Switch to the Course model (Ollama) to run simulations or file a rating override."
            )
        }
