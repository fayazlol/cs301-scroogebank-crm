"""
AWS Lambda entrypoint for the existing Flask app using awsgi.

This allows running backend/user/auth/app.py on Lambda behind API Gateway
without modifying the application code.
"""

import awsgi

# Import the Flask app instance from the existing module
from app import app


def _build_multivalue_response(start_response, output):
    """Return a response dict that preserves duplicate headers (e.g. Set-Cookie)."""
    base_response = super(type(start_response), start_response).response(output)

    # Collect all header values emitted by Flask before awsgi flattens them.
    header_items = list(start_response.headers)
    if header_items:
        multi_value_headers = {}
        for key, value in header_items:
            multi_value_headers.setdefault(key, []).append(str(value))

        # Keep the first occurrence in the single-value headers map for compatibility.
        base_response['headers'] = {k: v_list[0] for k, v_list in multi_value_headers.items()}
        base_response['multiValueHeaders'] = multi_value_headers
    else:
        base_response.setdefault('multiValueHeaders', {})

    # Ensure required fields exist for the ALB/Lambda integration.
    base_response.setdefault('body', '')
    base_response.setdefault('isBase64Encoded', False)

    return base_response


def lambda_handler(event, context):
    """Lambda handler function expected by the ALB target group."""
    environ_builder, StartResponseClass = awsgi.select_impl(event, context)

    class MultiValueStartResponse(StartResponseClass):
        def response(self, output):
            return _build_multivalue_response(self, output)

    start_response = MultiValueStartResponse()
    output = app(environ_builder(event, context), start_response)
    return start_response.response(output)
