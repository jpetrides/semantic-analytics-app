"""Semantic Data Client for Tableau/Salesforce.

Provides two core operations:
1. List available semantic models
2. Analyze semantic data using natural language queries

These APIs bypass the Agent API limitations by directly querying
the Tableau semantic layer.
"""

import requests
from dataclasses import dataclass
from typing import Optional


@dataclass
class SemanticModel:
    """Represents a semantic model available for querying."""
    id: str
    api_name: str
    label: str
    description: Optional[str] = None
    dataspace: str = "default"
    categories: list = None
    
    def __post_init__(self):
        if self.categories is None:
            self.categories = []


class SemanticClientError(Exception):
    """Raised when a semantic API call fails."""
    pass


class SemanticClient:
    """Client for Salesforce Semantic Data APIs.
    
    Provides methods to:
    - List available semantic models
    - Query semantic data using natural language
    
    Usage:
        client = SemanticClient(domain, access_token)
        
        # Get available models
        models = client.get_models()
        
        # Query a specific model
        answer = client.analyze_data(
            model_api_name="sales_cloud_dashboard",
            question="What is our current win rate?"
        )
    """
    
    DEFAULT_API_VERSION = "66.0"
    
    def __init__(
        self, 
        domain: str, 
        access_token: str, 
        api_version: str = DEFAULT_API_VERSION
    ):
        """Initialize the semantic client.
        
        Args:
            domain: Salesforce domain (e.g., 'your-org.my.salesforce.com')
            access_token: OAuth access token
            api_version: Salesforce API version (default: 66.0)
        """
        self.domain = domain
        self.access_token = access_token
        self.api_version = api_version
        self.base_url = f"https://{domain}/services/data/v{api_version}"
    
    def _headers(self) -> dict:
        """Get request headers with authorization."""
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
    
    def get_models(
        self, 
        limit: int = 50, 
        offset: int = 0,
        label_filter: Optional[str] = None,
        category_filter: Optional[str] = None
    ) -> list[SemanticModel]:
        """Get a list of available semantic models.
        
        Args:
            limit: Maximum number of models to return
            offset: Pagination offset
            label_filter: Filter models containing this string in label
            category_filter: Filter models by category
            
        Returns:
            List of SemanticModel objects
            
        Raises:
            SemanticClientError: If the API call fails
        """
        url = f"{self.base_url}/ssot/semantic/models"
        
        params = {
            "limit": limit,
            "offset": offset
        }
        if label_filter:
            params["label"] = label_filter
        if category_filter:
            params["category"] = category_filter
        
        try:
            response = requests.get(
                url, 
                headers=self._headers(), 
                params=params,
                timeout=30
            )
            
            if response.status_code != 200:
                raise SemanticClientError(
                    f"Failed to get models ({response.status_code}): {response.text}"
                )
            
            data = response.json()
            models = []
            
            for item in data.get("items", []):
                models.append(SemanticModel(
                    id=item.get("id"),
                    api_name=item.get("apiName"),
                    label=item.get("label"),
                    description=item.get("description"),
                    dataspace=item.get("dataspace", "default"),
                    categories=item.get("categories", [])
                ))
            
            return models
            
        except requests.RequestException as e:
            raise SemanticClientError(f"Network error: {str(e)}")
    
    def get_model_by_api_name(self, api_name: str) -> Optional[SemanticModel]:
        """Get a specific model by its API name.
        
        Args:
            api_name: The model's API name
            
        Returns:
            SemanticModel if found, None otherwise
        """
        models = self.get_models(limit=100)
        for model in models:
            if model.api_name == api_name:
                return model
        return None
    
    def analyze_data(
        self, 
        model_api_name: str, 
        question: str,
        target_entity_type: str = "sdm",
        timeout: int = 60
    ) -> str:
        """Analyze semantic data using natural language.
        
        This is the core query method that sends a natural language question
        to the Tableau semantic layer and returns an AI-generated answer.
        
        Args:
            model_api_name: The API name of the semantic model to query
            question: Natural language question about the data
            target_entity_type: Entity type (default: "sdm" for semantic data model)
            timeout: Request timeout in seconds (default: 60, queries can be slow)
            
        Returns:
            AI-generated answer string with data insights
            
        Raises:
            SemanticClientError: If the API call fails
            
        Example:
            answer = client.analyze_data(
                model_api_name="sales_cloud_dashboard_dataverse_26978985",
                question="What is our current win rate?"
            )
            # Returns: "The current win rate for all opportunities closed 
            #           in the current fiscal year is 3.7%..."
        """
        # Use v65.0 for tableau endpoint as tested
        url = f"https://{self.domain}/services/data/v65.0/tableau/analyze-semantic-data"
        
        payload = {
            "utterance": question,
            "targetEntityType": target_entity_type,
            "targetEntityIdOrApiName": model_api_name
        }
        
        try:
            response = requests.post(
                url,
                headers=self._headers(),
                json=payload,
                timeout=timeout
            )
            
            # 200 and 201 are both successful responses
            if response.status_code not in [200, 201]:
                error_text = response.text
                # Check for common errors
                if "UNKNOWN_EXCEPTION" in error_text:
                    raise SemanticClientError(
                        f"Query failed. Verify the model API name '{model_api_name}' is correct. "
                        f"Use get_models() to list available models."
                    )
                raise SemanticClientError(
                    f"Query failed ({response.status_code}): {error_text}"
                )
            
            data = response.json()
            return data.get("answer", "No answer returned")
            
        except requests.Timeout:
            raise SemanticClientError(
                f"Query timed out after {timeout}s. Try a simpler question or increase timeout."
            )
        except requests.RequestException as e:
            raise SemanticClientError(f"Network error: {str(e)}")
