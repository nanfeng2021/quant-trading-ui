"""Quant Trading UI - Backend"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import strategies, backtest, dashboard, history, simulation

app = FastAPI(
    title="Quant Trading API",
    description="Strategy management, backtesting, and simulated trading backend",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(strategies.router, prefix="/api")
app.include_router(backtest.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(history.router, prefix="/api")
app.include_router(simulation.router, prefix="/api")


@app.get("/")
def root():
    return {
        "name": "Quant Trading Platform",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}
