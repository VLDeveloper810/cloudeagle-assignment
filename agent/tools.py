import httpx
import logging
import asyncio
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger("country_agent.tools")

async def fetch_country_data(country_name: str) -> Tuple[Optional[Dict[str, Any]], Optional[str], Optional[str]]:
    """
    Fetches country data from REST Countries API.
    Returns (data, error, error_type).
    """
    url = f"https://restcountries.com/v3.1/name/{country_name}"
    
    delays = [0, 1, 2]
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        for attempt, delay in enumerate(delays):
            if delay > 0:
                await asyncio.sleep(delay)
                
            try:
                response = await client.get(url)
                logger.info(f"API called: {url}, status_code: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    if data and isinstance(data, list):
                        return data[0], None, None
                    else:
                        return None, f"I couldn't find '{country_name}' in the REST Countries database. It may be misspelled or not a recognized country.", "invalid_country"
                elif response.status_code == 404:
                    return None, f"I couldn't find '{country_name}' in the REST Countries database. It may be misspelled or not a recognized country.", "invalid_country"
                elif response.status_code == 400:
                    return None, "The country name couldn't be processed by the data source.", "api_error"
                
            except httpx.TimeoutException:
                logger.warning(f"Timeout on attempt {attempt + 1} for {url}")
                if attempt == 2:
                    return None, "The request to the country data service timed out. Please try again.", "api_error"
            except Exception as e:
                logger.warning(f"Error on attempt {attempt + 1} for {url}: {e}")
                if attempt == 2:
                    return None, "The country data service is currently unavailable. Please try again in a moment.", "api_error"
                    
        return None, "The country data service is currently unavailable. Please try again in a moment.", "api_error"
