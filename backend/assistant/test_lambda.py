"""
Local testing script for the AI assistant Lambda function.
Run this script to test the Lambda handler locally before deployment.
"""
import json
import os
from lambda_handler import lambda_handler


def test_health_check():
    """Test the health check endpoint."""
    print("\n" + "="*60)
    print("TEST: Health Check")
    print("="*60)
    
    event = {
        "httpMethod": "GET",
        "path": "/health",
        "requestContext": {"elb": {}}
    }
    
    response = lambda_handler(event, None)
    print(f"Status: {response['statusCode']}")
    print(f"Body: {response['body']}")
    assert response['statusCode'] == 200


def test_assistant_query():
    """Test the assistant query endpoint."""
    print("\n" + "="*60)
    print("TEST: Assistant Query")
    print("="*60)
    
    query_data = {
        "query": "How do I add a new client?",
        "user_role": "agent",
        "session_id": "test-session-123"
    }
    
    event = {
        "httpMethod": "POST",
        "path": "/api/assistant/query",
        "body": json.dumps(query_data),
        "requestContext": {"elb": {}}
    }
    
    response = lambda_handler(event, None)
    print(f"Status: {response['statusCode']}")
    
    if response['statusCode'] == 200:
        body = json.loads(response['body'])
        print(f"Response: {body['response'][:200]}...")
    else:
        print(f"Error: {response['body']}")


def test_missing_query():
    """Test error handling for missing query parameter."""
    print("\n" + "="*60)
    print("TEST: Missing Query Parameter")
    print("="*60)
    
    query_data = {
        "user_role": "agent"
    }
    
    event = {
        "httpMethod": "POST",
        "path": "/api/assistant/query",
        "body": json.dumps(query_data),
        "requestContext": {"elb": {}}
    }
    
    response = lambda_handler(event, None)
    print(f"Status: {response['statusCode']}")
    print(f"Body: {response['body']}")
    assert response['statusCode'] == 400


def test_admin_query():
    """Test query from admin user."""
    print("\n" + "="*60)
    print("TEST: Admin User Query")
    print("="*60)
    
    query_data = {
        "query": "How do I manage CRM users?",
        "user_role": "admin"
    }
    
    event = {
        "httpMethod": "POST",
        "path": "/api/assistant/query",
        "body": json.dumps(query_data),
        "requestContext": {"elb": {}}
    }
    
    response = lambda_handler(event, None)
    print(f"Status: {response['statusCode']}")
    
    if response['statusCode'] == 200:
        body = json.loads(response['body'])
        print(f"Response: {body['response'][:200]}...")


def test_conversation_history():
    """Test query with conversation history."""
    print("\n" + "="*60)
    print("TEST: Query with Conversation History")
    print("="*60)
    
    query_data = {
        "query": "What about editing their information?",
        "user_role": "agent",
        "conversation_history": [
            {
                "role": "user",
                "content": "How do I view client details?"
            },
            {
                "role": "assistant",
                "content": "To view client details, go to the Clients page and click on a client."
            }
        ]
    }
    
    event = {
        "httpMethod": "POST",
        "path": "/api/assistant/query",
        "body": json.dumps(query_data),
        "requestContext": {"elb": {}}
    }
    
    response = lambda_handler(event, None)
    print(f"Status: {response['statusCode']}")
    
    if response['statusCode'] == 200:
        body = json.loads(response['body'])
        print(f"Response: {body['response'][:200]}...")


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("AI ASSISTANT LAMBDA - LOCAL TESTING")
    print("="*60)
    
    # Check for GOOGLE_API_KEY
    if not os.getenv("GOOGLE_API_KEY"):
        print("\n⚠️  WARNING: GOOGLE_API_KEY environment variable not set!")
        print("Some tests may fail. Set it with: export GOOGLE_API_KEY='your-key-here'")
        print("\nRunning basic tests only...\n")
        
        test_health_check()
        test_missing_query()
        
    else:
        print("\n✓ GOOGLE_API_KEY found")
        print("\nRunning all tests...\n")
        
        # Run all tests
        test_health_check()
        test_missing_query()
        test_assistant_query()
        test_admin_query()
        test_conversation_history()
    
    print("\n" + "="*60)
    print("TESTS COMPLETED")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()

