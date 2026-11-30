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
        if "simulate" in text:
            return {
                "tool": "simulate_realignment",
                "arguments": {
                    "team_season": last["content"],
                    "target_schedule": last["content"],
                },
            }
        if "override" in text or "update" in text:
            return {
                "tool": "request_rating_override",
                "arguments": {
                    "team_season": last["content"],
                    "new_rating": last["content"],
                },
            }
        if "request" in text or "status" in text:
            return {
                "tool": "check_request",
                "arguments": {"request_id": last["content"]},
            }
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
        return {
            "text": "I'm not sure how to help with that. I can check a team rating, schedule, simulation, or change request."
        }
