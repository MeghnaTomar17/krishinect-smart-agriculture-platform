"""
KrishiNect - ai_modules/price_forecasting/client.py

Purpose:
    Phase 2 placeholder client for Price Forecasting

Responsibilities:
    HTTP adapter to ml-services (no implementation)

Future Dependencies:
    ml-services/price-forecasting

TODOs:
    - Do not implement ML logic
    - Add health-check stub only
"""

class PriceForecastingClient:
    """Calls external ML service when Phase 2 starts."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url

    async def predict(self, payload: dict) -> dict:
        raise NotImplementedError("Phase 2: integrate Price Forecasting")
