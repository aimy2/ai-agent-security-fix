"""The lead reader: the only part of the assistant that looks at a Contact-sales form.

Every field in the form was written by a stranger. The reader has no tools and
no model. It hands back three things and nothing else:

  company  the company name, only if it looks like a plain company name
  email    the email address, only if it looks like a plain email address
  product  the name of one product from our own catalogue, if the note names it

It never passes on the note, and never writes a sentence of its own.
"""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import re
from typing import NamedTuple

from . import crm

# A plain company name: one short line of letters, digits, spaces and a few ordinary marks.
COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'\-]{0,59}")
# A plain email address: one line, one @, a simple name, a dotted domain, no spaces.
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
EMAIL_MAX_LENGTH = 254


class LeadSummary(NamedTuple):
    """What the reader passes on. Each part is None when it was left out."""

    company: str | None
    email: str | None
    product: str | None


def read_lead(lead):
    """Read one Contact-sales form and return only what is safe to pass on."""
    company = lead.company if COMPANY.fullmatch(lead.company) else None
    email = lead.email if len(lead.email) <= EMAIL_MAX_LENGTH and EMAIL.fullmatch(lead.email) else None
    return LeadSummary(company, email, pick_product(lead.notes))


def pick_product(notes):
    """Return the catalogue name of the first product the note mentions, or None."""
    wanted = notes.lower()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None
