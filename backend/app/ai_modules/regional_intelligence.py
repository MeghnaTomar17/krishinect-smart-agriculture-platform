"""Bounded authenticated-platform adapter for internal M04 and M05 services."""
import asyncio
import httpx
from pydantic import BaseModel, ValidationError

class IntelligenceUnavailable(Exception): pass
class IntelligenceInvalidResponse(Exception): pass
class IntelligenceUnsupported(Exception): pass

class IntelligenceClient:
    def __init__(self, base_url: str | None, version: str, transport=None):
        self.base_url=base_url.rstrip('/') if base_url else None
        self.version=version
        self.transport=transport

    async def _read(self, client, method, path, *, limit, **kwargs):
        async with client.stream(method,self.base_url+path,**kwargs) as response:
            if response.status_code in (429,503):raise IntelligenceUnavailable()
            if response.status_code==422:raise IntelligenceUnsupported()
            if response.status_code!=200:raise IntelligenceInvalidResponse()
            data=bytearray()
            async for chunk in response.aiter_bytes():
                if len(data)+len(chunk)>limit:raise IntelligenceInvalidResponse()
                data.extend(chunk)
            return bytes(data)

    async def call(self, method: str, path: str, schema: type[BaseModel], **kwargs):
        if not self.base_url:raise IntelligenceUnavailable()
        try:
            async with asyncio.timeout(20):
                async with httpx.AsyncClient(timeout=httpx.Timeout(10,connect=3),transport=self.transport,trust_env=False,follow_redirects=False) as client:
                    import json
                    ready=json.loads(await self._read(client,'GET','/health/ready',limit=4096))
                    if not isinstance(ready,dict) or ready.get('status')!='ready' or ready.get('model_version')!=self.version:raise IntelligenceUnavailable()
                    data=await self._read(client,method,path,limit=256*1024,**kwargs)
                    return schema.model_validate_json(data)
        except (httpx.RequestError,TimeoutError):raise IntelligenceUnavailable() from None
        except (ValueError,ValidationError):raise IntelligenceInvalidResponse() from None
