import requests
import os
from app.api.core.config import settings

def fetch_lead(leadgen_id: str, access_token: str | None = None) -> dict:
    token = access_token or getattr(settings, "Meta_Access_token", None) or os.getenv("META_ACCESS_TOKEN")

    if not token or token.strip() == "":
        raise ValueError("No access token found")

    url = f"https://graph.facebook.com/v18.0/{leadgen_id}?access_token={token}&fields=field_data,created_time,form_id"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching lead {leadgen_id}: {e}")
        raise
