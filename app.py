"""Semantic Analytics App - Streamlit Application.

A chat interface for querying Tableau semantic models using natural language.
Users can select a semantic data model and ask questions about their data.
"""

import streamlit as st
from dotenv import load_dotenv
import os

from src.auth import get_access_token, AuthenticationError
from src.semantic_client import SemanticClient, SemanticClientError

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Semantic Analytics",
    page_icon="📊",
    layout="centered"
)

st.title("📊 Semantic Analytics")
st.caption("Ask questions about your data using natural language")


def get_config():
    """Get configuration from environment variables."""
    config = {
        "domain": os.getenv("SF_DOMAIN"),
        "client_id": os.getenv("SF_CLIENT_ID"),
        "client_secret": os.getenv("SF_CLIENT_SECRET"),
        "default_model": os.getenv("DEFAULT_MODEL_API_NAME"),
    }
    
    missing = [k for k, v in config.items() if not v and k != "default_model"]
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
    
    return config


@st.cache_resource(ttl=3600)
def get_semantic_client():
    """Initialize and cache the semantic client.
    
    Caches for 1 hour to avoid re-authenticating on every request.
    """
    config = get_config()
    token = get_access_token(
        config["domain"],
        config["client_id"],
        config["client_secret"]
    )
    return SemanticClient(config["domain"], token)


@st.cache_data(ttl=300)
def get_available_models():
    """Get list of available semantic models.
    
    Caches for 5 minutes to avoid repeated API calls.
    """
    client = get_semantic_client()
    return client.get_models()


# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "selected_model" not in st.session_state:
    st.session_state.selected_model = None

# Sidebar with model selection
with st.sidebar:
    st.header("Data Source")
    
    try:
        models = get_available_models()
        
        if models:
            # Create options for selectbox
            model_options = {m.label: m.api_name for m in models}
            
            # Get default selection
            config = get_config()
            default_label = None
            if config.get("default_model"):
                for m in models:
                    if m.api_name == config["default_model"]:
                        default_label = m.label
                        break
            
            # Model selector
            selected_label = st.selectbox(
                "Select Semantic Model",
                options=list(model_options.keys()),
                index=list(model_options.keys()).index(default_label) if default_label else 0,
                help="Choose the data model to query"
            )
            
            st.session_state.selected_model = model_options[selected_label]
            
            # Show model details
            selected_model_obj = next((m for m in models if m.label == selected_label), None)
            if selected_model_obj:
                st.markdown("---")
                st.markdown(f"**API Name:** `{selected_model_obj.api_name}`")
                if selected_model_obj.description:
                    st.markdown(f"**Description:** {selected_model_obj.description}")
                if selected_model_obj.categories:
                    st.markdown(f"**Categories:** {', '.join(selected_model_obj.categories)}")
        else:
            st.warning("No semantic models found in your org.")
            
    except AuthenticationError as e:
        st.error(f"Authentication failed: {str(e)}")
        st.info("Check your SF_DOMAIN, SF_CLIENT_ID, and SF_CLIENT_SECRET in .env")
    except SemanticClientError as e:
        st.error(f"Failed to load models: {str(e)}")
    except ValueError as e:
        st.error(str(e))
        st.info("Please configure your .env file with the required credentials.")
    
    st.markdown("---")
    
    # Clear chat button
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    
    st.markdown("---")
    st.markdown("### Example Questions")
    st.markdown("""
    - "What is our current win rate?"
    - "Show me sales by region"
    - "What are the top 5 accounts by revenue?"
    - "How has pipeline changed over time?"
    """)

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask a question about your data..."):
    
    if not st.session_state.selected_model:
        st.error("Please select a semantic model from the sidebar first.")
    else:
        # Add user message to history
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Get response
        with st.chat_message("assistant"):
            with st.spinner("Analyzing data..."):
                try:
                    client = get_semantic_client()
                    answer = client.analyze_data(
                        model_api_name=st.session_state.selected_model,
                        question=prompt
                    )
                    
                    st.markdown(answer)
                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": answer
                    })
                    
                except SemanticClientError as e:
                    error_msg = f"Error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })
                except Exception as e:
                    error_msg = f"Unexpected error: {str(e)}"
                    st.error(error_msg)
