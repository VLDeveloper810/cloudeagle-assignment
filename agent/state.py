from typing import TypedDict, List, Dict, Optional

class AgentState(TypedDict):
    user_query: str
    country_name: Optional[str]
    requested_fields: List[str]
    raw_api_data: Optional[Dict]
    filtered_data: Optional[Dict]
    error: Optional[str]
    error_type: Optional[str]
    final_answer: Optional[str]
    source_url: Optional[str]
