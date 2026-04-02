from coohom_client import CoohomClient, load_env
from getter import list_active_projects

# Load environment variables
load_env()

# Initialize client
client = CoohomClient()
print(f"API Base: {client.base_url}")
print(f"API Key: {client.api_key[:5]}...")

try:
    # Try to get active projects
    projects = list_active_projects()
    print(f"Found projects: {projects}")
except Exception as e:
    print(f"Error: {e}")