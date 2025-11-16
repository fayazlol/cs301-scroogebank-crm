"""Backend services package."""

# Import submodules to make them accessible as package attributes
# This ensures tests can import correctly in all CI/CD environments
try:
    from . import assistant
except ImportError:
    pass  # assistant module may not have all dependencies in test environment

try:
    from . import account
except ImportError:
    pass

try:
    from . import client
except ImportError:
    pass

try:
    from . import log
except ImportError:
    pass

try:
    from . import mailer
except ImportError:
    pass

try:
    from . import transaction
except ImportError:
    pass

try:
    from . import user
except ImportError:
    pass
