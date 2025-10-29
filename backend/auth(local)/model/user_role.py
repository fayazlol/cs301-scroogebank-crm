from enum import Enum
from typing import Literal

class UserRole(Enum):
    ADMIN = "admin"
    AGENT = "agent"

# Type alias for better type hints
UserRoleType = Literal["admin", "agent"]
