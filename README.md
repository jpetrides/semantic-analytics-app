# Semantic Analytics App

A Streamlit application for querying Tableau semantic data models using natural language. Ask questions about your data and get AI-generated insights.

## Features

- Browse and select from available semantic data models
- Ask questions in plain English
- Get AI-powered answers with data insights
- Simple chat interface with conversation history

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env` with your Salesforce credentials:

```bash
SF_DOMAIN=your-org.my.salesforce.com
SF_CLIENT_ID=your_consumer_key
SF_CLIENT_SECRET=your_consumer_secret
```

### 3. Run the App

```bash
streamlit run app.py
```

## Salesforce Setup

### Create an External Client App

1. Go to **Setup** > **App Manager** > **New Connected App**
2. Enable **OAuth Settings**
3. Select **Enable Client Credentials Flow**
4. Add OAuth Scope: `api`, `cdp_api`
5. Assign a **Run-As User** with access to semantic models
6. Copy the **Consumer Key** and **Consumer Secret** to your `.env`

### Required Permissions

The Run-As User needs:
- Access to Tableau/CRM Analytics
- Permission to view semantic data models
- API access enabled

## Usage

1. **Select a Model**: Use the sidebar dropdown to choose a semantic data model
2. **Ask Questions**: Type natural language questions in the chat input
3. **View Answers**: AI-generated insights appear in the chat

### Example Questions

- "What is our current win rate?"
- "Show me sales by region"
- "What are the top 5 accounts by revenue?"
- "How has pipeline changed over time?"

## Project Structure

```
├── app.py                  # Streamlit UI
├── src/
│   ├── auth.py            # OAuth authentication
│   └── semantic_client.py # Semantic API client
├── .env.example           # Environment template
├── requirements.txt       # Dependencies
└── CLAUDE.md             # Developer documentation
```

## API Overview

This app uses two Salesforce REST APIs:

| Endpoint | Purpose |
|----------|---------|
| `GET /ssot/semantic/models` | List available semantic models |
| `POST /tableau/analyze-semantic-data` | Query data with natural language |

See [CLAUDE.md](CLAUDE.md) for detailed API documentation.

## Deployment

### Heroku

```bash
heroku create your-app-name
heroku config:set SF_DOMAIN=your-org.my.salesforce.com
heroku config:set SF_CLIENT_ID=your_key
heroku config:set SF_CLIENT_SECRET=your_secret
git push heroku main
```

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["streamlit", "run", "app.py", "--server.port=8501"]
```

## Troubleshooting

### "No semantic models found"
- Verify the Run-As User has access to semantic models
- Check that semantic models exist in your org

### Query returns error
- Ensure you're using the model's `apiName`, not its `label`
- The API names are shown in the sidebar when you select a model

### Authentication fails
- Verify your `SF_DOMAIN` uses `.my.salesforce.com` format
- Check that Client Credentials Flow is enabled on your Connected App
- Ensure the Consumer Key/Secret are correct

## License

MIT
