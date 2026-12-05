"""The one follow-up after a records or tour-pack request.

This is the note the promise ledger already opens and does not send.
It tells the person how to read the page they asked for. It is not a
rating, and it does not promise a future inspection in a state whose
file is not refreshed often enough.

Texas links stay unsent because those pages are hidden.
"""

from __future__ import annotations

NO_FUTURE_INSPECTION = frozenset({"MO", "CO"})
HIDDEN_STATES = frozenset({"TX"})
BLOCKED_EMAIL = "nedberke@gmail.com"


def follow_up_note(product: str, facility_name: str, state_code: str | None) -> dict[str, str] | None:
    """Copy for one follow-up. None means do not send."""
    code = (state_code or "").upper()
    if code in HIDDEN_STATES:
        return None
    name = facility_name.strip() or "this home"
    if product == "records_email":
        details = (
            f"You asked for the inspection record for {name}. "
            "The page lists the visits the state has published. "
            "A new visit is not a score, and a quiet visit is not a clean record."
        )
        if code in NO_FUTURE_INSPECTION:
            details += (
                " This state does not email when a new inspection is posted, "
                "because that file is not refreshed often enough to promise an update."
            )
        else:
            details += (
                " If you asked to be emailed when the state posts a new inspection, "
                "that note goes out only after that state's check finishes."
            )
        return {
            "summary": f"How to read the public record for {name}",
            "details": details,
        }
    if product == "tour_pack":
        return {
            "summary": f"Take the public record on a tour of {name}",
            "details": (
                f"You asked for the tour questions for {name}. "
                "Take the state's published inspection record with you. "
                "The questions are not a rating of the home."
            ),
        }
    return None


def address_blocked(email: str) -> bool:
    return email.strip().lower() == BLOCKED_EMAIL
