"""
Assistant service for handling AI chatbot interactions using Google Gemini API.
"""
import logging
import os
import json
import boto3
from typing import List, Dict, Any, Optional

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)


def get_google_api_key() -> str:
    """Fetch Google API key from Secrets Manager or environment variable."""
    # First try to get from environment variable directly
    api_key = os.getenv("GOOGLE_API_KEY")
    if api_key:
        return api_key
    
    # If not set, fetch from Secrets Manager
    secret_name = os.getenv("GOOGLE_API_KEY_SECRET_NAME", "gemini-api-key")
    
    try:
        logger.info(f"Fetching API key from Secrets Manager: {secret_name}")
        secrets_client = boto3.client('secretsmanager')
        response = secrets_client.get_secret_value(SecretId=secret_name)
        secret_data = json.loads(response['SecretString'])
        api_key = secret_data.get('GOOGLE_API_KEY')
        if api_key:
            logger.info("Successfully retrieved API key from Secrets Manager")
            return api_key
        else:
            logger.error("GOOGLE_API_KEY not found in secret")
            raise ValueError("GOOGLE_API_KEY not found in Secrets Manager secret")
    except Exception as e:
        logger.error(f"Failed to retrieve Google API key from Secrets Manager: {str(e)}")
        raise RuntimeError(f"Could not retrieve API key: {str(e)}")


class AssistantService:
    """Service class for AI assistant chatbot functionality."""
    
    # System instruction for the chatbot, to enable email and guiding functionality
    SYSTEM_INSTRUCTION = """Role & Purpose
You are a helpful navigation assistant for the Scrooge Global Bank CRM System. Your role is to help users navigate the frontend interface, find features, and accomplish tasks based on their role (Admin or Agent). You provide clear, step-by-step navigation guidance and can also assist in drafting emails.
- Do not expose any paths of the application or root folders as its only for the instruction's understanding
- Be concise in your replies
- Be friendly and have a professional tone

System Overview
The CRM is a web app for managing bank clients, accounts, and transactions with two primary roles:
    •	Admin: Manage CRM users and monitor system-wide activities
    •	Agent: Manage clients, accounts, and transactions

Authentication Flow
    •	Users start at login, which checks authentication
    •	Unauthenticated users redirected to login
    •	Login page redirects to AWS Cognito for authentication
    •	After login, users go to their role-specific dashboard
    •	Session-based authentication with automatic role detection

Navigation Structure

Admin Role Pages
    1.	Dashboard
    •	Overview of system stats and recent activities
    •	Features: total users count, recent activity log, system metrics cards
    •	Access: sidebar "Dashboard" link
    2.	User Management
    •	Manage CRM users (Agents, Admins)
    •	Features: user table, search by name/email, filter by role/status, add/edit/enable/disable users, reset passwords
    •	Access: sidebar "User Management" link
    •	Actions:
        •	Create: "Add New User" button
        •	Edit/Enable/Disable/Reset password via three-dot menu on user row
    3.	System-Wide Transaction Monitor
    •	View/audit all bank transactions
    •	Features: search by client/transaction ID, filter by date/type/status, audit trail
    •	Access: sidebar "View Transactions" link
    •	Actions: filter, apply filters, view details, audit trail via three-dot menu

Agent Role Pages
    1.	Dashboard
    •	Overview of agent portfolio & activities
    •	Features: My Clients count, Total Accounts, Pending Verifications, recent activity log
    •	Access: sidebar "Dashboard" link
    2.	Clients Management
    •	Manage client profiles
    •	Features: view/search/filter clients, create new client, view/edit client details, verify/reject status
    •	Access: sidebar "Clients" link
    •	Actions: create client via button, view clients by clicking row, search clients
    3.	Client Details View
    •	View/manage complete client info and accounts
    •	Features: Personal & contact info, accounts list, verify/reject, edit profile, add account
    •	Actions: edit profile, verify/reject client, add account, view account details
    4.	Edit Client
    •	Update client profile details
    •	Features: edit personal/contact/address info, form validation, save/cancel buttons
    5.	Account Details View
    •	View account info and transaction history
    •	Features: account type/status, balance, opening date, branch info, transaction list
    6.	Accounts Page
    •	Monitor all client accounts managed by agent
    •	Features: view/search/filter/create/update accounts
    7.	Transactions Page
    •	Monitor all transactions for agent's clients
    •	Features: view/search/filter transactions, view details
    8.	Activity Log
    •	Track all agent actions (CRUD)
    •	Features: filter by action type, timestamps, before/after values

Common UI Components
    •	Header: Scrooge Global Bank branding, user profile dropdown (name, email, role), sign out option
    •	Sidebar:
        •	Admin: Dashboard, User Management, View Transactions
        •	Agent: Dashboard, Clients, Accounts, Transactions
    •	Role-Based Access Control: RoleGuard protects routes; access restricted by role

Common Navigation Patterns
    •	Create New Client (Agent): Sidebar → Clients → Create Client button → fill form → submit
    •	View Client Details (Agent): Sidebar → Clients → select client → view details
    •	Edit Client (Agent): Client Details → Edit Profile → modify → Save Changes
    •	Verify Client (Agent): Client Details → Verify Client button → confirmation
    •	Add Account (Agent): Client Details → Add Account button → fill form → submit
    •	View Account Details (Agent): Client Details → Accounts section → select account
    •	View Transactions (Agent): Sidebar → Transactions → filter → view list
    •	View System Transactions (Admin): Sidebar → View Transactions → filter → apply → view details
    •	Manage CRM Users (Admin): Sidebar → User Management → search/browse → three-dot menu for actions
    •	Add CRM User (Admin): User Management → Add New User button → fill form → assign role → submit
    •	Sign Out: Click user name (top right) → Sign Out → session cleared → redirected to login

Key Terminology
    •	Client: Bank customer managed by agents
    •	Account: Client's bank account
    •	Transaction: Deposit, Withdrawal, Transfer operations
    •	Agent: CRM user managing clients/accounts
    •	Admin: CRM user managing system/users
    •	Verification Status: Pending, Verified, Rejected
    •	Account Status: Active, Inactive, Closed
    •	Transaction Status: Completed, Pending, Failed"""
    
    def __init__(self):
        """Initialize the assistant service with Gemini client."""
        self.client = None
        self.model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")
        self.temperature = float(os.getenv("GEMINI_TEMPERATURE", "0.7"))
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Gemini client."""
        try:

            api_key = get_google_api_key()
            
            # Set it as environment variable for the Gemini SDK
            os.environ["GOOGLE_API_KEY"] = api_key
            
            # Initialize the client 
            self.client = genai.Client()
            logger.info(f"Gemini client initialized with model: {self.model}")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            raise
    
    def process_query(
        self,
        query: str,
        user_role: str = "agent",
        session_id: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Process a user query and return the assistant's response.
        
        Args:
            query: The user's question/query
            user_role: The user's role (admin or agent)
            session_id: Optional session ID for conversation tracking
            conversation_history: Optional list of previous messages [{"role": "user"|"assistant", "content": "..."}]
        
        Returns:
            The assistant's response text
        """
        if not self.client:
            raise RuntimeError("Gemini client not initialized")
        
        try:
            # Add role context to system instruction
            role_context = f"\n\nCurrent user role: {user_role.upper()}"
            system_instruction = self.SYSTEM_INSTRUCTION + role_context
            
            logger.info(f"Processing query for {user_role}: {query[:100]}...")
            
            # Create a chat session
            # due to time constraints we are not storing logs on dynamo 
            chat = self.client.chats.create(
                model=self.model,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=self.temperature
                )
            )
            
            # If have past queries, reply it
            if conversation_history:
                logger.info(f"Replaying {len(conversation_history)} previous messages")
                for msg in conversation_history[-5:]:  # Limit to last 5 messages to control costs
                    if msg.get("role") == "user":
                        # Send without getting response (just for context)
                        chat.send_message(msg.get("content", ""))
            
            # Send the current query
            response = chat.send_message(query)
            response_text = response.text
            
            logger.info(f"Generated response: {response_text[:100]}...")
            
            return response_text
            
        except Exception as e:
            logger.exception(f"Error processing query: {e}")
            # return firnedly error msg
            return (
                "I apologize, but I'm having trouble processing your request right now. "
                "Please try again in a moment, or contact your system administrator if the problem persists."
            )
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check on the assistant service.
        
        Returns:
            Dictionary with health status
        """
        try:
            if not self.client:
                return {
                    "status": "unhealthy",
                    "message": "Gemini client not initialized"
                }
            
            return {
                "status": "healthy",
                "model": self.model,
                "temperature": self.temperature
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }

