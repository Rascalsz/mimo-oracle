from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router

app = FastAPI(
    title="MiMo Oracle",
    description="AI-Powered Cross-Chain Oracle Aggregator & Anomaly Detection",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
async def root():
    return {
        "name": "MiMo Oracle",
        "version": "1.0.0",
        "description": "AI-Powered Cross-Chain Oracle Aggregator & Anomaly Detection",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
