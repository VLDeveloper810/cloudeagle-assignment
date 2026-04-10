# 🌍 Country Information AI Agent

![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C32?style=for-the-badge)
![Gemini](https://img.shields.io/badge/Gemini-8E75B2?style=for-the-badge&logo=google)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)

A production-ready **Stateful AI Agent** that answers questions about countries around the world using grounded, live data from the [REST Countries API](https://restcountries.com/). 

Built for reliability, observability, and deterministic reasoning using **LangGraph**, **FastAPI**, and **Gemini**.

---

## 🏗️ Architecture

Instead of relying on a single magic LLM prompt, this agent utilizes a formal **State Graph** using LangGraph. This ensures every step is explicit, debuggable, traceable, and error-tolerant.

```mermaid
graph TD
    %% Nodes
    __start__([__start__])
    __end__([__end__])
    
    identify_intent[identify_intent]
    invoke_tool[invoke_tool]
    synthesize_answer[synthesize_answer]
    handle_error[handle_error]
    
    %% Standard Edges
    __start__ --> identify_intent
    handle_error --> __end__
    synthesize_answer --> __end__
    
    %% Conditional Edges (dashed)
    identify_intent -.-> invoke_tool
    identify_intent -.-> handle_error
    
    invoke_tool -.-> synthesize_answer
    invoke_tool -.-> handle_error

    %% Styling to mimic the Langgraph dark theme
    classDef default fill:#1e1e1e,stroke:#4a4a4a,stroke-width:1px,color:#fff;
    classDef startend fill:#2d2d2d,stroke:#555,stroke-width:1px,color:#fff,rx:20,ry:20;
    classDef intent fill:#3a3018,stroke:#8b733d,stroke-width:1px,color:#ecd086;
    classDef tool fill:#1c3624,stroke:#3b704c,stroke-width:1px,color:#86e5a4;
    classDef err fill:#2a313c,stroke:#4c6280,stroke-width:1px,color:#a9c2e3;
    classDef synth fill:#1b2a38,stroke:#346187,stroke-width:1px,color:#8cc4f0;

    class __start__,__end__ startend;
    class identify_intent intent;
    class invoke_tool tool;
    class handle_error err;
    class synthesize_answer synth;
```

### 🧠 The Graph Pipeline
1. **Node 1: Intent Identification:** Uses `with_structured_output` to extract the target country and infer the requested data fields strictly mapped to the API schema.
2. **Node 2: Tool Invocation:** Fetches live data via `httpx.AsyncClient` utilizing a 5-second timeout and exponential backoff retry logic. Data is highly filtered prior to sending it back to the LLM.
3. **Node 3: Answer Synthesis:** The LLM receives purely grounded API data and transforms it into conversational UI text. Missing fields are explicitly acknowledged rather than hallucinated.

*If an error is detected at any node (e.g., API 404, invalid country request), LangGraph dynamically routes State to a universal `handle_error` node for graceful degradation.*

---

## ⚙️ Setup & Installation

**1. Clone and enter the project folder:**
```bash
git clone <repository_url>
cd country-agent
```

**2. Setup a virtual environment:**
```bash
python -m venv env
# On Windows
env\Scripts\activate
# On macOS/Linux
source env/bin/activate
```

**3. Install dependencies:**
```bash
pip install -r requirements.txt
```

**4. Configure APIs:**
Copy `.env.example` to `.env`. This project relies on Google's Gemini models for intent parsing and synthesis. You will also need LangSmith keys to use the visual Studio!
```env
GOOGLE_API_KEY=your_google_api_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_api_key_here
LANGCHAIN_PROJECT=country_agent
```

---

## 🚀 Running the Project

### Option A: Standard FastAPI Server 
To run the production REST server locally over uvicorn:
```bash
# Export the python path
set PYTHONPATH=.   # Windows
# export PYTHONPATH=. # Linux/macOS

uvicorn api.main:app --reload
```
Navigate to **http://127.0.0.1:8000/docs** to access the interactive Swagger UI and test the `POST /ask` endpoint.

**API Example:**
```json
// POST /ask
{
  "question": "What is the population of Germany?"
}

// 200 OK Response
{
  "answer": "The population of Germany is approximately 83.2 million.",
  "country": "Germany",
  "fields_used": ["population"],
  "source": "https://restcountries.com/v3.1/name/Germany",
  "error": null
}
```

### Option B: LangGraph Visual Dev Studio
Because the codebase includes a formal `langgraph.json` configuration, you can view the agent state visually.

From the absolute repository root, run:
```bash
langgraph dev --allow-blocking
```
This boots up a live interactive debugger linking to LangSmith, ensuring you can visualize state transfers and deterministic node routing on exactly how edge cases trigger.

---

## 🛡️ Edge Cases Handled

The `handle_error` node strictly handles failure without leaking confusing internal logs to the end-user:
- **Off-topic queries:** Requesting non-countries (e.g., *"What is the population of Narnia?"*) routes directly to error handler.
- **Vague queries:** Requesting a country with no specific fields triggers a standard summary default payload.
- **Upstream Failures:** 404 tracking gracefully resolves invalid API hits (e.g., *"Wakanda"*).
- **Missing Data:** If the API officially returns `null` for a key, the LLM will explicitly assert the data is missing rather than attempting to hallucinate a response.
