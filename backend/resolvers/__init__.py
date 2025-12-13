"""
Resolvers package - resolves email addresses
"""

from .email_resolver import (
    resolve_email,
    resolve_emails_for_profiles,
    prioritize_relevant_people,
)

__all__ = [
    "resolve_email",
    "resolve_emails_for_profiles",
    "prioritize_relevant_people",
]

