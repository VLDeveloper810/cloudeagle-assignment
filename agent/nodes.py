import logging
from typing import Dict, Any
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from agent.state import AgentState
from agent.prompts import INTENT_PROMPT, SYNTHESIS_PROMPT, ERROR_PROMPT
from agent.tools import fetch_country_data

logger = logging.getLogger("country_agent.nodes")

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

class IntentOutput(BaseModel):
    country_name: str | None = Field(description="Normalized English name or null if not found")
    requested_fields: list[str] = Field(description="List of requested field keys")

async def identify_intent_node(state: AgentState) -> dict:
    user_query = state["user_query"]
    logger.info(f"Agent started: user_query={user_query}")
    
    prompt = PromptTemplate.from_template(INTENT_PROMPT)
    llm_with_tools = llm.with_structured_output(IntentOutput)
    
    chain = prompt | llm_with_tools
    
    try:
        result = await chain.ainvoke({"user_query": user_query})
        
        country_name = result.country_name
        requested_fields = result.requested_fields
        
        logger.info(f"Intent identified: country_name={country_name}, requested_fields={requested_fields}")
        
        if not country_name:
            return {
                "error": "I couldn't identify a valid country in your question. Please mention a specific country name (e.g. 'What is the population of Brazil?')",
                "error_type": "invalid_country"
            }
        
        if not requested_fields:
            return {
                "error": "I wasn't sure what information you needed. Try asking like: 'What is the capital of Japan?' or 'What currency does Germany use?'",
                "error_type": "no_fields"
            }
        
        return {
            "country_name": country_name,
            "requested_fields": requested_fields
        }
        
    except Exception as e:
        logger.error(f"Error in identify_intent_node: {e}")
        return {
            "error": "Failed to parse intent.",
            "error_type": "api_error"
        }

async def invoke_tool_node(state: AgentState) -> dict:
    country_name = state["country_name"]
    requested_fields = state["requested_fields"]
    
    data, error, error_type = await fetch_country_data(country_name)
    
    if error:
        logger.error(f"Error occurred: error_type={error_type}, error message={error}")
        return {
            "error": error,
            "error_type": error_type,
            "source_url": f"https://restcountries.com/v3.1/name/{country_name}"
        }
        
    filtered_data = {}
    for key in requested_fields:
        filtered_data[key] = extract_field(data, key)
        
    return {
        "raw_api_data": data,
        "filtered_data": filtered_data,
        "source_url": f"https://restcountries.com/v3.1/name/{country_name}"
    }

def extract_field(data: dict, key: str) -> Any:
    if key == "population":
        return data.get("population")
    elif key == "capital":
        capitals = data.get("capital", [])
        return capitals[0] if capitals else None
    elif key == "currency":
        currencies = data.get("currencies", {})
        if not currencies:
            return None
        parts = [f"{code} ({c.get('name', 'Unknown')})" for code, c in currencies.items()]
        return ", ".join(parts)
    elif key == "language":
        languages = data.get("languages", {})
        return ", ".join(languages.values()) if languages else None
    elif key == "region":
        return data.get("region")
    elif key == "subregion":
        return data.get("subregion")
    elif key == "flag":
        flags = data.get("flags", {})
        return flags.get("png") or flags.get("svg")
    elif key == "area":
        return data.get("area")
    elif key == "timezone":
        timezones = data.get("timezones", [])
        return ", ".join(timezones) if timezones else None
    elif key == "demonym":
        demonyms = data.get("demonyms", {})
        eng = demonyms.get("eng", {})
        m = eng.get("m")
        f = eng.get("f")
        return f"{m}/{f}" if m else None
    elif key == "calling_code":
        idd = data.get("idd", {})
        root = idd.get("root", "")
        suffixes = idd.get("suffixes", [])
        return root + suffixes[0] if root and suffixes else None
    elif key == "tld":
        tld_list = data.get("tld", [])
        return ", ".join(tld_list) if tld_list else None
    elif key == "independent":
        return data.get("independent")
    elif key == "landlocked":
        return data.get("landlocked")
    elif key == "borders":
        border_list = data.get("borders", [])
        return ", ".join(border_list) if border_list else "None (no land borders)"
    elif key == "continent":
        continents = data.get("continents", [])
        return continents[0] if continents else None
    elif key == "un_member":
        return data.get("unMember")
    elif key == "start_of_week":
        return data.get("startOfWeek")
    elif key == "car_side":
        car = data.get("car", {})
        return car.get("side")
    elif key == "coat_of_arms":
        coa = data.get("coatOfArms", {})
        return coa.get("png") or coa.get("svg")
    elif key == "native_name":
        native = data.get("name", {}).get("nativeName", {})
        if native:
            first_entry = list(native.values())[0]
            return first_entry.get("official")
        return None
    elif key == "official_name":
        return data.get("name", {}).get("official")
    elif key == "alt_spellings":
        alt_spellings = data.get("altSpellings", [])
        return ", ".join(alt_spellings) if alt_spellings else None
    elif key == "gini":
        gini_dict = data.get("gini", {})
        if gini_dict:
            latest_year = max(gini_dict.keys())
            return f"{gini_dict[latest_year]} ({latest_year})"
        return None
    elif key == "fifa":
        return data.get("fifa")
    elif key == "maps_google":
        return data.get("maps", {}).get("googleMaps")
    elif key == "maps_openstreet":
        return data.get("maps", {}).get("openStreetMaps")
    elif key == "translations":
        trans = data.get("translations", {})
        parts = [f"{lang}: {info.get('official', info.get('common'))}" for lang, info in trans.items()]
        return ", ".join(parts[:5]) if parts else None
    elif key == "postal_code":
        pc = data.get("postalCode", {})
        return pc.get("format") if pc else None
    return None

async def synthesize_answer_node(state: AgentState) -> dict:
    user_query = state["user_query"]
    country_name = state["country_name"]
    filtered_data = state["filtered_data"]
    requested_fields = state["requested_fields"]
    
    formatted_lines = []
    for key in requested_fields:
        val = filtered_data.get(key)
        if val is not None:
            formatted_lines.append(f"  {key}: {val}")
        else:
            formatted_lines.append(f"  {key}: [NOT AVAILABLE IN DATA SOURCE]")
    
    filtered_data_formatted = "\n".join(formatted_lines)
    
    prompt = PromptTemplate.from_template(SYNTHESIS_PROMPT)
    chain = prompt | llm
    
    result = await chain.ainvoke({
        "user_query": user_query,
        "country_name": country_name,
        "filtered_data_formatted": filtered_data_formatted
    })
    
    final_answer = result.content.strip()
    logger.info(f"Answer generated: length={len(final_answer)}")
        
    return {"final_answer": final_answer}

async def handle_error_node(state: AgentState) -> dict:
    user_query = state["user_query"]
    error = state["error"]
    error_type = state["error_type"]
    
    prompt = PromptTemplate.from_template(ERROR_PROMPT)
    chain = prompt | llm
    
    result = await chain.ainvoke({
        "user_query": user_query,
        "error": error,
        "error_type": error_type
    })
    
    final_answer = result.content.strip()
    logger.info(f"Error returned to user: length={len(final_answer)}")
    
    return {"final_answer": final_answer}
