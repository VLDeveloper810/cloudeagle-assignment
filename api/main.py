import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from dotenv import load_dotenv

load_dotenv()

from api.schemas import AskRequest, AskResponse, HealthResponse
from agent.graph import run_agent

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("country_agent")

app = FastAPI(
    title="Country Information Agent",
    description="An AI agent that answers questions about countries using live data.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)

@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    try:
        result = await run_agent(request.question)
        return AskResponse(**result)
    except Exception as e:
        logger.error(f"Error processing request: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="ok",
        version="1.0.0",
        service="country-information-agent"
    )

@app.get("/")
async def read_root():
    return RedirectResponse(url="/docs")
