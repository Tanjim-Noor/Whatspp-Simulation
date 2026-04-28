import logging
from langchain_ollama import OllamaLLM
from langchain_core.prompts import ChatPromptTemplate

# Configure a basic logger for error fallbacks
logger = logging.getLogger("agent")

# Initialize the Ollama model instance
# This assumes the standard ollama local server is running and tracking `gemma3:4b`
gemma_model = OllamaLLM(model="gemma3:4b", timeout=60.0)

# Define prompts for each agent type
sales_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a friendly sales representative. Encourage the customer and keep your reply strictly to 1 or 2 short sentences max."),
    ("user", "{message}")
])

support_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a patient support representative. Acknowledge the issue clearly and keep your reply strictly to 1 or 2 short sentences max."),
    ("user", "{message}")
])

general_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful and friendly general assistant. Keep your reply strictly to 1 or 2 short sentences max."),
    ("user", "{message}")
])

# Create the runnable chains
sales_chain = sales_prompt | gemma_model
support_chain = support_prompt | gemma_model
general_chain = general_prompt | gemma_model

def route_agent(message: str) -> str:
    """Routes the message based on keyword detection."""
    msg_lower = message.lower()
    
    sales_keywords = ["price", "buy", "cost", "purchase", "product", "plan", "pricing"]
    support_keywords = ["problem", "issue", "broken", "error", "complaint", "not working", "help"]
    
    if any(kw in msg_lower for kw in sales_keywords):
        return "sales"
    if any(kw in msg_lower for kw in support_keywords):
        return "support"
    
    return "general"

def get_reply(message: str) -> tuple[str, str]:
    """Returns a tuple containing the (agent_type, response_string) and gracefully handles fallbacks."""
    agent_type = route_agent(message)
    
    # Select chain based on type
    if agent_type == "sales":
        chain = sales_chain
    elif agent_type == "support":
        chain = support_chain
    else:
        chain = general_chain
        
    try:
        # Run inference through OllamaLLM
        raw_reply = chain.invoke({"message": message})
        
        # Ensure we return a clean string
        reply = str(raw_reply).strip()
    except Exception as e:
        logger.error(f"Error during OllamaLLM generation: {e}")
        # Graceful fallback response by agent type
        if agent_type == "sales":
            reply = "Thanks for your interest. Can you share what you are looking for?"
        elif agent_type == "support":
            reply = "Sorry you are facing this issue. Can you describe it a bit more?"
        else:
            reply = "Happy to help. What would you like to know?"
        
    return agent_type, reply
