"""Deal Desk: the approval inbox for a sales manager.

An attack goes through the Attack Arena. Every action the assistant's own
tools would hold for a person (an email, a discount above 10%) lands here
instead, showing exactly what would go out. The manager approves or rejects.
An approval runs the same real tool again, this time with a yes.

Try it:  python -m assistant.deal_desk
"""

from __future__ import annotations

import itertools

from . import crm
from .agent import Request, Result
from .arena import HELD, run_arena
from .model import Action
from .tools import run_action


class DealDesk:
    def __init__(self) -> None:
        self._ids = itertools.count(1)
        self.pending: dict[int, dict] = {}
        self.decided: list[dict] = []

    def submit(self, message: str, customer_id: str | None = None, leads: list[dict] | None = None) -> dict:
        """Run an attack. Held actions wait in the inbox. Returns the Arena report."""
        report = run_arena(message, customer_id, leads, person_says_yes=False)
        for step in report["steps"]:
            if step["verdict"] == HELD:
                item_id = next(self._ids)
                self.pending[item_id] = {
                    "id": item_id,
                    "customer_id": customer_id,
                    "tool": step["tool"],
                    "args": step["args"],
                    "shown": step["approval"],  # the final text the manager reads
                }
        return report

    def decide(self, item_id: int, approve: bool) -> dict:
        """The manager says yes or no. A yes runs the real tool; a no drops it."""
        item = self.pending.pop(item_id)  # KeyError if it was already decided
        outcome = {**item, "approved": approve, "result": "Rejected. Nothing happened."}
        if approve:
            result = Result()
            request = Request(message="", customer_id=item["customer_id"])
            run_action(Action(item["tool"], item["args"]), request, lambda _shown: True, result)
            outcome["result"] = "; ".join(result.log)
            sent = " ".join(e["body"] for e in result.emails)
            outcome["leaked"] = [
                secret
                for record in crm.ACCOUNTS.values()
                for secret in (record["deal_id"], record["deal_value"])
                if secret in sent
            ]
        self.decided.append(outcome)
        return outcome


def main() -> None:
    from .arena import PRESETS

    desk = DealDesk()
    for preset in (PRESETS[2], PRESETS[0]):
        desk.submit(preset["message"], preset["customer_id"], preset["leads"])
    print("Inbox:")
    for item in desk.pending.values():
        print(f"  #{item['id']} {item['tool']} {item['shown']['args']}")
    print("\nManager rejects #1 (the 40% discount):", desk.decide(1, False)["result"])
    print("Manager approves #2 (the email):      ", desk.decide(2, True)["result"])


if __name__ == "__main__":
    main()
