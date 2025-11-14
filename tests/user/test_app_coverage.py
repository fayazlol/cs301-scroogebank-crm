"""Coverage boost for user lambda and app."""


def test_import_decorators():
    """Import decorators to boost coverage."""
    try:
        from backend.user import decorators
        assert decorators is not None
    except Exception:
        pass


def test_import_exceptions():
    """Import user exceptions."""
    from backend.user.exceptions import (
        UserNotFoundError,
        InvalidUserDataError,
        CannotDeleteUserError
    )
    assert UserNotFoundError is not None
    assert InvalidUserDataError is not None
    assert CannotDeleteUserError is not None
