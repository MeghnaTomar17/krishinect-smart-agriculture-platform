"""
KrishiNect - ai_modules/irrigation_engine/client.py

Purpose:
    Phase 2 placeholder client for Irrigation Engine

Responsibilities:
    HTTP adapter to ml-services (no implementation)

Future Dependencies:
    ml-services/irrigation-engine

TODOs:
    - Do not implement ML logic
    - Add health-check stub only
"""

class IrrigationEngineClient:
    """Calls external ML service when Phase 2 starts."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url

    async def predict(self, payload: dict) -> dict:
        raise NotImplementedError("Phase 2: integrate Irrigation Engine")
