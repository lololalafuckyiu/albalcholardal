"""
Database operations using Supabase.
Handles all interactions with the requests and targets tables.
"""

from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY
from typing import List, Dict, Optional
from datetime import datetime

# Initialize Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


# ============== REQUEST OPERATIONS ==============

async def add_request(name: str, user_id: int, user_name: Optional[str], source: str) -> bool:
    """
    Add a new request to the database.
    Returns True if successful, False if duplicate exists.
    """
    name_lower = name.lower()
    
    # Check for duplicates
    existing = supabase.table("requests").select("*").eq("name_lower", name_lower).eq("status", "pending").execute()
    
    if existing.data:
        return False
    
    # Insert new request
    supabase.table("requests").insert({
        "name": name,
        "name_lower": name_lower,
        "requested_by_id": str(user_id),
        "requested_by_name": user_name,
        "source": source,
        "status": "pending",
        "timestamp": datetime.utcnow().isoformat()
    }).execute()
    
    return True


async def get_all_requests() -> List[Dict]:
    """Get all pending requests ordered by timestamp."""
    response = supabase.table("requests").select("*").eq("status", "pending").order("timestamp").execute()
    return response.data


async def get_user_requests(user_id: int) -> List[Dict]:
    """Get all requests made by a specific user."""
    response = supabase.table("requests").select("*").eq("requested_by_id", str(user_id)).order("timestamp").execute()
    return response.data


async def mark_request_done(name: str) -> Optional[Dict]:
    """
    Mark a request as done by name.
    Returns the request data if found, None otherwise.
    """
    name_lower = name.lower()
    
    # Find the request
    response = supabase.table("requests").select("*").eq("name_lower", name_lower).eq("status", "pending").execute()
    
    if not response.data:
        return None
    
    request = response.data[0]
    
    # Update status
    supabase.table("requests").update({"status": "done"}).eq("id", request["id"]).execute()
    
    return request


async def remove_request(name: str) -> bool:
    """
    Remove a request from the database.
    Returns True if found and removed, False otherwise.
    """
    name_lower = name.lower()
    
    # Find the request
    response = supabase.table("requests").select("*").eq("name_lower", name_lower).eq("status", "pending").execute()
    
    if not response.data:
        return False
    
    request = response.data[0]
    
    # Delete the request
    supabase.table("requests").delete().eq("id", request["id"]).execute()
    
    return True


async def check_duplicate(name: str) -> Optional[str]:
    """
    Check if a request already exists.
    Returns the status if found, None otherwise.
    """
    name_lower = name.lower()
    response = supabase.table("requests").select("status").eq("name_lower", name_lower).eq("status", "pending").execute()
    
    if response.data:
        return response.data[0]["status"]
    
    return None


# ============== TARGET (GROUP/CHANNEL) OPERATIONS ==============

async def add_target(chat_id: int, title: str) -> bool:
    """
    Add a new target group/channel.
    Returns True if successful, False if already exists.
    """
    try:
        supabase.table("targets").insert({
            "chat_id": str(chat_id),
            "title": title
        }).execute()
        return True
    except Exception:
        return False


async def remove_target(chat_id: int) -> bool:
    """Remove a target group/channel."""
    response = supabase.table("targets").delete().eq("chat_id", str(chat_id)).execute()
    return len(response.data) > 0


async def get_all_targets() -> List[Dict]:
    """Get all registered target groups/channels."""
    response = supabase.table("targets").select("*").execute()
    return response.data


async def update_target_pinned_message(chat_id: int, message_id: int):
    """Update the pinned message ID for a target."""
    supabase.table("targets").update({
        "pinned_message_id": str(message_id)
    }).eq("chat_id", str(chat_id)).execute()


async def get_target_pinned_message(chat_id: int) -> Optional[int]:
    """Get the pinned message ID for a target."""
    response = supabase.table("targets").select("pinned_message_id").eq("chat_id", str(chat_id)).execute()
    
    if response.data and response.data[0]["pinned_message_id"]:
        return int(response.data[0]["pinned_message_id"])
    
    return None