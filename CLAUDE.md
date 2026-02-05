# Semantic Analytics App - Development Guide

## Overview

This application enables natural language querying of Tableau semantic data models through Salesforce APIs. Users can select a semantic data model and ask questions about their data in plain English, receiving AI-generated insights.

## Architecture

The app uses **two Salesforce REST API endpoints** to provide semantic analytics:

### 1. List Semantic Models
```
GET /services/data/v66.0/ssot/semantic/models
```
Returns available semantic data models in the org. Each model has:
- `apiName` - The identifier used for queries (NOT the label!)
- `label` - Human-readable display name
- `description` - Model description
- `id` - Salesforce record ID

### 2. Analyze Semantic Data
```
POST /services/data/v65.0/tableau/analyze-semantic-data
```
Executes a natural language query against a semantic model.

**Request:**
```json
{
  "utterance": "What is our current win rate?",
  "targetEntityType": "sdm",
  "targetEntityIdOrApiName": "sales_cloud_dashboard_dataverse_26978985"
}
```

**Response:**
```json
{
  "answer": "The current win rate for all opportunities closed in the current fiscal year is 3.7%..."
}
```

## Key Discovery: API Name vs Label

**CRITICAL:** The `targetEntityIdOrApiName` field requires the model's `apiName`, NOT its `label`.

For example:
- Label: `sales_cloud_dashboard_dataverse_20251009_092258`
- API Name: `sales_cloud_dashboard_dataverse_26978985` ← Use this!

Always use `get_models()` to discover the correct API names.

## Project Structure

```
tnext-concierge-app-api/
├── app.py                    # Streamlit UI
├── src/
│   ├── __init__.py
│   ├── auth.py              # OAuth authentication (client credentials flow)
│   └── semantic_client.py   # Core API client for semantic queries
├── .env                     # Credentials (not in git)
├── .env.example             # Credential template
├── requirements.txt         # Python dependencies
├── Procfile                 # Heroku deployment
└── runtime.txt              # Python version
```

## Core Components

### SemanticClient (`src/semantic_client.py`)

The main client class with two methods:

```python
from src.auth import get_access_token
from src.semantic_client import SemanticClient

# Initialize
token = get_access_token(domain, client_id, client_secret)
client = SemanticClient(domain, token)

# List available models
models = client.get_models()
for m in models:
    print(f"{m.label} -> {m.api_name}")

# Query a model
answer = client.analyze_data(
    model_api_name="sales_cloud_dashboard_dataverse_26978985",
    question="What is our current win rate?"
)
print(answer)
```

### Authentication (`src/auth.py`)

Uses OAuth 2.0 Client Credentials flow:

```python
from src.auth import get_access_token

token = get_access_token(
    domain="your-org.my.salesforce.com",
    client_id="your_consumer_key",
    client_secret="your_consumer_secret"
)
```

**Salesforce Setup Required:**
1. Create an External Client App in Setup
2. Enable "Client Credentials Flow"
3. Assign a Run-As User with appropriate permissions
4. Copy Consumer Key and Secret to `.env`

## Environment Variables

```bash
# Required
SF_DOMAIN=your-org.my.salesforce.com
SF_CLIENT_ID=your_consumer_key
SF_CLIENT_SECRET=your_consumer_secret

# Optional
DEFAULT_MODEL_API_NAME=sales_cloud_dashboard_dataverse_26978985
```

## Running the App

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your credentials

# Run locally
streamlit run app.py
```

## API Reference

### GET /ssot/semantic/models

List semantic models with optional filtering.

**Query Parameters:**
- `limit` (int): Max results to return
- `offset` (int): Pagination offset
- `label` (string): Filter by label substring
- `category` (string): Filter by category

**Response:**
```json
{
  "count": 3,
  "total": 3,
  "items": [
    {
      "id": "2SMWs0000008wWfOAI",
      "apiName": "sales_cloud_dashboard_dataverse_26978985",
      "label": "sales_cloud_dashboard_dataverse_20251009_092258",
      "description": "Provides a 360-degree view of sales performance...",
      "dataspace": "default",
      "categories": []
    }
  ]
}
```

### POST /tableau/analyze-semantic-data

Query a semantic model using natural language.

**Request Body:**
```json
{
  "utterance": "Your question here",
  "targetEntityType": "sdm",
  "targetEntityIdOrApiName": "model_api_name"
}
```

**Response:**
```json
{
  "answer": "AI-generated answer with data insights..."
}
```

**Notes:**
- Queries can take 10-20+ seconds for complex questions
- The AI considers all data in the semantic model
- Responses include markdown formatting

## Testing via curl

```bash
# 1. Get access token
TOKEN=$(curl -s -X POST "https://YOUR_DOMAIN.my.salesforce.com/services/oauth2/token" \
  -d "grant_type=client_credentials" \
  -d "client_id=YOUR_CLIENT_ID" \
  -d "client_secret=YOUR_CLIENT_SECRET" | jq -r '.access_token')

# 2. List semantic models
curl -s "https://YOUR_DOMAIN.my.salesforce.com/services/data/v66.0/ssot/semantic/models" \
  -H "Authorization: Bearer $TOKEN" | jq '.items[] | {label, apiName}'

# 3. Query a model
curl -s -X POST "https://YOUR_DOMAIN.my.salesforce.com/services/data/v65.0/tableau/analyze-semantic-data" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "utterance": "What is our win rate?",
    "targetEntityType": "sdm",
    "targetEntityIdOrApiName": "YOUR_MODEL_API_NAME"
  }' | jq '.answer'
```

## Error Handling

### Common Errors

**UNKNOWN_EXCEPTION with error code 197758693:**
- Usually means wrong `targetEntityIdOrApiName`
- Verify you're using `apiName`, not `label`
- Use `get_models()` to find correct API names

**Invalid token:**
- Token may have expired (typically 8 hours)
- Re-authenticate to get fresh token

**Query timeout:**
- Complex queries can exceed default timeout
- Increase `timeout` parameter in `analyze_data()`
- Try simplifying the question

## Design Decisions

### Why Not the Agent API?

We originally tried using the Salesforce Agent API with the Analytics Agent. However:
- The Agent API requires dashboard context that's only available within the Salesforce UI
- When called externally, the agent responds: "I need a bit more context..."
- The `/tableau/analyze-semantic-data` endpoint bypasses this limitation entirely

### Why Client Credentials Flow?

- Simplest OAuth flow for server-to-server integration
- No user interaction required
- Token refresh is automatic (just re-authenticate)
- Appropriate for backend services and scheduled jobs

## Future Enhancements

Potential improvements to consider:
- Model caching with configurable TTL
- Query history/favorites
- Export results to CSV/Excel
- Multi-model comparison queries
- Scheduled report generation
- Integration with other visualization tools
