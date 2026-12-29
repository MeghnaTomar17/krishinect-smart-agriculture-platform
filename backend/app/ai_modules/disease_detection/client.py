"""Private M03 HTTP adapter; no image storage or preprocessing alteration."""
import asyncio
import httpx
from app.schemas.disease_detection import DiseaseResponse


class DiseaseUnavailable(Exception): pass
class DiseaseBadResponse(Exception): pass
class DiseaseInvalidImage(Exception): pass


class DiseaseDetectionClient:
    def __init__(self, base_url: str, transport=None):
        self.base_url = base_url.rstrip('/')
        self.transport = transport

    async def predict(self, data: bytes, image_format: str, include_gradcam: bool) -> DiseaseResponse:
        try:
            async with asyncio.timeout(20):
                async with httpx.AsyncClient(timeout=httpx.Timeout(10, connect=3), follow_redirects=False, trust_env=False, transport=self.transport) as client:
                    async with client.stream('GET', f'{self.base_url}/health/ready') as ready:
                        if ready.status_code != 200:
                            raise DiseaseUnavailable()
                    async with client.stream('POST', f'{self.base_url}/predict', params={'top_k':3,'include_gradcam':str(include_gradcam).lower()},
                                              files={'file':('leaf',data,{'JPEG':'image/jpeg','PNG':'image/png','WEBP':'image/webp'}[image_format])}) as response:
                        if response.status_code in (413,422): raise DiseaseInvalidImage()
                        if response.status_code in (429,503): raise DiseaseUnavailable()
                        if response.status_code != 200: raise DiseaseBadResponse()
                        body=bytearray()
                        async for chunk in response.aiter_bytes():
                            if len(body)+len(chunk)>128*1024: raise DiseaseBadResponse()
                            body.extend(chunk)
                    try:
                        result = DiseaseResponse.model_validate_json(bytes(body))
                        if (result.gradcam is not None) != include_gradcam: raise ValueError()
                        return result
                    except ValueError:
                        raise DiseaseBadResponse() from None
        except (httpx.RequestError, TimeoutError):
            raise DiseaseUnavailable() from None
