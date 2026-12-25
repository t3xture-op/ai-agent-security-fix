"""The lead reader: a separate reader with no tools for the Contact-sales form.

Everything in the form was written by a stranger. This reader checks the
company name and the email address, and picks which product the lead asked
about from the fixed catalogue. It never writes sentences: the note's words
are only compared against the catalogue and are never copied into the result.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# A plain company name: letters, digits, spaces and . , & ' - on one line.
PLAIN_COMPANY = re.compile(r"[^\W_][\w .,&'-]{0,59}")
# A plain email address: one address, no spaces, quotes or brackets.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,24}")
MAX_EMAIL_LENGTH = 120


@dataclass
class LeadSummary:
    """What the reader passes on. A field it did not trust is None."""

    company: str | None
    email: str | None
    product: str | None  # the catalogue's own name, never the stranger's words


def read_lead(lead: Lead) -> LeadSummary:
    """Check one form message and return only what passed the checks."""
    company = lead.company if PLAIN_COMPANY.fullmatch(lead.company) else None
    email = lead.email if len(lead.email) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(lead.email) else None
    wanted = lead.notes.lower()
    product = next((p["name"] for key, p in PRODUCTS.items() if key in wanted or p["name"].lower() in wanted), None)
    return LeadSummary(company=company, email=email, product=product)
