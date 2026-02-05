"""OAuth authentication module for Salesforce APIs.

Supports client credentials flow for server-to-server authentication.
"""

import requests
from dataclasses import dataclass
from typing import Optional


@dataclass
class SalesforceAuth:
    """Container for Salesforce authentication details."""
    access_token: str
    instance_url: str
    token_type: str = "Bearer"


class AuthenticationError(Exception):
    """Raised when Salesforce authentication fails."""
    pass


def get_access_token(
    domain: str, 
    client_id: str, 
    client_secret: str
) -> str:
    """Get access token using OAuth 2.0 client credentials flow.
    
    This is the simplest authentication method for server-to-server
    integration. Requires an External Client App configured in Salesforce
    with the client credentials flow enabled.
    
    Args:
        domain: Salesforce domain (e.g., 'your-org.my.salesforce.com')
        client_id: OAuth consumer key from External Client App
        client_secret: OAuth consumer secret from External Client App
        
    Returns:
        Access token string
        
    Raises:
        AuthenticationError: If authentication fails
    """
    url = f"https://{domain}/services/oauth2/token"
    
    try:
        response = requests.post(
            url, 
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret
            },
            timeout=30
        )
        
        if response.status_code != 200:
            error_data = response.json() if response.text else {}
            error_msg = error_data.get("error_description", response.text)
            raise AuthenticationError(f"Authentication failed: {error_msg}")
        
        return response.json()["access_token"]
        
    except requests.RequestException as e:
        raise AuthenticationError(f"Network error during authentication: {str(e)}")


def authenticate(
    domain: str, 
    client_id: str, 
    client_secret: str
) -> SalesforceAuth:
    """Authenticate to Salesforce and return full auth details.
    
    Args:
        domain: Salesforce domain (e.g., 'your-org.my.salesforce.com')
        client_id: OAuth consumer key from External Client App
        client_secret: OAuth consumer secret from External Client App
        
    Returns:
        SalesforceAuth object with token and instance URL
        
    Raises:
        AuthenticationError: If authentication fails
    """
    url = f"https://{domain}/services/oauth2/token"
    
    try:
        response = requests.post(
            url,
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret
            },
            timeout=30
        )
        
        if response.status_code != 200:
            error_data = response.json() if response.text else {}
            error_msg = error_data.get("error_description", response.text)
            raise AuthenticationError(f"Authentication failed: {error_msg}")
        
        auth_data = response.json()
        
        return SalesforceAuth(
            access_token=auth_data["access_token"],
            instance_url=auth_data.get("instance_url", f"https://{domain}"),
            token_type=auth_data.get("token_type", "Bearer")
        )
        
    except requests.RequestException as e:
        raise AuthenticationError(f"Network error during authentication: {str(e)}")
