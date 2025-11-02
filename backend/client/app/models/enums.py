from enum import Enum


class UserGroup(str, Enum):
	"""Canonical Cognito user groups used for authorization."""
	ADMIN = "Admin"
	AGENT = "Agent"


class VerificationStatus(str, Enum):
	"""Client verification status enum."""
	PENDING = "Pending"
	VERIFIED = "Verified"
	REJECTED = "Rejected"


class Gender(str, Enum):
	"""Client gender enum."""
	MALE = "Male"
	FEMALE = "Female"
	NON_BINARY = "Non-binary"
	PREFER_NOT_TO_SAY = "Prefer not to say"

