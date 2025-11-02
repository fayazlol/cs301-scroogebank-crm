"""
AWS Lambda entrypoint for the existing Flask app using awsgi.

This allows running backend/user/auth/app.py on Lambda behind API Gateway
without modifying the application code.
"""

import awsgi  # type: ignore

# Import the Flask app instance from the existing module
from app import app


def _extract_set_cookie_multi(response: dict) -> None:
    """Promote repeated Set-Cookie headers into multiValueHeaders."""
    headers = response.setdefault("headers", {})
    multi = response.setdefault("multiValueHeaders", {})
    set_cookie_values = []

    # awsgi flattens duplicate header names, so pull them out explicitly
    for key in list(headers.keys()):
        if key.lower() == "set-cookie":
            value = headers.pop(key)
            if isinstance(value, list):
                set_cookie_values.extend(value)
            else:
                set_cookie_values.append(value)

    if set_cookie_values:
        # Existing multi-value entries should be preserved/merged
        existing = multi.get("Set-Cookie", [])
        if not isinstance(existing, list):
            existing = [existing]
        multi["Set-Cookie"] = existing + set_cookie_values


def lambda_handler(event, context):
    """Lambda handler function expected by ALB/API Gateway."""
    response = awsgi.response(app, event, context)
    _extract_set_cookie_multi(response)
    return response
