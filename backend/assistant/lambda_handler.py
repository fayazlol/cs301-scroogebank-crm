"""
AWS Lambda handler for AI assistant chatbot integration.
Handles POST /api/assistant/query requests routed through ALB.
"""
import json
import logging
import os
import sys
from typing import Dict, Any

try:
    from assistant_service import AssistantService
except ImportError:
    from backend.assistant.assistant_service import AssistantService

logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

if not logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter('[%(levelname)s] %(asctime)s %(name)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

for handler in logger.handlers:
    handler.flush = lambda: sys.stdout.flush()

logger.info("Assistant Lambda function initialized - logging configured")

assistant_service = None

def get_assistant_service() -> AssistantService:
    """Lazily initialize and return the assistant service."""
    global assistant_service
    if assistant_service is None:
        assistant_service = AssistantService()
    return assistant_service


def is_alb_event(event: Dict[str, Any]) -> bool:
    """Detect ALB (HTTP) invocation payload shape."""
    if not isinstance(event, dict):
        return False
    
    # Check for HTTP method first (most reliable)
    if "httpMethod" in event:
        return True
    
    # Classic ALB payloads include "requestContext": {"elb": {...}}
    rc = event.get("requestContext", {})
    if isinstance(rc, dict) and "elb" in rc:
        return True
    
    # Lambda as ALB target (HTTP API) may include requestContext.http
    if isinstance(rc, dict) and "http" in rc:
        return True
    
    return False


def _alb_response(body: Any, status_code: int = 200) -> Dict[str, Any]:
    """Return ALB-compatible Lambda response."""
    return {
        "statusCode": status_code,
        "statusDescription": f"{status_code} {'OK' if status_code == 200 else 'ERROR'}",
        "isBase64Encoded": False,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": os.getenv("CORS_ALLOW_ORIGIN", "https://crm.itsag1t3.com"),
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        },
        "body": json.dumps(body, default=str),
    }


def lambda_handler(event: Dict[str, Any], context: Any) -> Any:
    """Main Lambda handler - routes based on invocation source."""
    logger.info(f"Lambda invoked with event keys: {list(event.keys())}")
    
    # Check if this is an ALB request
    if is_alb_event(event):
        logger.info("Detected ALB invocation")
        return handle_alb_request(event, context)
    
    logger.warning(f"Unknown invocation source. Event: {json.dumps(event, default=str)[:500]}")
    return _alb_response({"message": "unknown invocation source"}, 400)


def handle_alb_request(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    ALB -> Lambda HTTP handler.
    - OPTIONS * -> CORS preflight
    - GET /health -> health check
    - POST /api/assistant/query -> process chatbot query
    
    Authentication is enforced by ALB with Cognito before requests reach this Lambda.
    """
    # Determine method/path
    method = event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method")
    path = event.get("path") or event.get("rawPath") or "/"
    
    logger.info(f"Processing {method} {path}")

    # Handle CORS preflight
    if method == "OPTIONS":
        return _alb_response({"message": "CORS preflight"}, 200)

    # Health check (no auth required)
    if method == "GET" and path == "/health":
        return _alb_response({"status": "ok", "service": "assistant-chatbot"}, 200)

    # process chatbot request
    if method == "POST" and path == "/api/assistant/query":
        try:
            body = event.get("body", "{}")
            if event.get("isBase64Encoded", False):
                import base64
                body = base64.b64decode(body).decode('utf-8')
            
            request_data = json.loads(body) if isinstance(body, str) else body
            
            # Extract query and optional session/user info
            query = request_data.get("query", "").strip()
            session_id = request_data.get("session_id")
            user_role = request_data.get("user_role", "agent")  # Default to agent
            conversation_history = request_data.get("conversation_history", [])
            
            # Validate query
            if not query:
                return _alb_response({"error": "query parameter is required"}, 400)
            
            logger.info(f"Processing query for user_role={user_role}, session_id={session_id}")
            
            # Get assistant service and process query
            service = get_assistant_service()
            response_text = service.process_query(
                query=query,
                user_role=user_role,
                session_id=session_id,
                conversation_history=conversation_history
            )
            
            response_body = {
                "response": response_text,
                "session_id": session_id
            }
            
            return _alb_response(response_body, 200)
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in request body: {e}")
            return _alb_response({"error": "invalid JSON in request body"}, 400)
        except ValueError as e:
            logger.error(f"Invalid request parameters: {e}")
            return _alb_response({"error": str(e)}, 400)
        except Exception as ex:
            logger.exception("Error processing assistant query")
            return _alb_response({"error": f"Internal server error: {str(ex)}"}, 500)

    # Route not found
    return _alb_response({"message": "not found"}, 404)


