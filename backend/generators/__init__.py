"""
Generators package - generates roles and emails
"""

from .role_generator import generate_roles
from .email_generator import llm_generate_email

__all__ = ["generate_roles", "llm_generate_email"]

