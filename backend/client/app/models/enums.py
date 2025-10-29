from enum import Enum


class UserGroup(str, Enum):
	"""Canonical Cognito user groups used for authorization."""
	ADMIN = "Admin"
	AGENT = "Agent"


