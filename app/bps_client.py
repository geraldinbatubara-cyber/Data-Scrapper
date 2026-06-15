from typing import Any

import httpx


class BPSAPIError(RuntimeError):
    pass


class BPSClient:
    def __init__(self, api_key: str, base_url: str, timeout: float = 30.0) -> None:
        if not api_key:
            raise BPSAPIError("BPS_API_KEY belum dikonfigurasi di file .env")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        query = {**params, "key": self.api_key}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(f"{self.base_url}/{path.lstrip('/')}", params=query)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise BPSAPIError(f"Gagal menghubungi Web API BPS: {exc}") from exc

        payload = response.json()
        if payload.get("status") == "Error" or payload.get("error"):
            raise BPSAPIError(payload.get("message") or payload.get("error") or "BPS API error")
        return payload

    async def domains(self, domain_type: str = "all", province: str | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {"type": domain_type}
        if province:
            params["prov"] = province
        return await self._get("domain", params)

    async def static_tables(
        self, domain: str, page: int = 1, keyword: str | None = None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "model": "statictable",
            "lang": "ind",
            "domain": domain,
            "page": page,
        }
        if keyword:
            params["keyword"] = keyword
        return await self._get("list/", params)

    async def static_table(self, domain: str, table_id: int) -> dict[str, Any]:
        return await self._get(
            "view/",
            {
                "model": "statictable",
                "lang": "ind",
                "domain": domain,
                "id": table_id,
            },
        )

    async def dynamic_data(
        self,
        domain: str,
        variable: int,
        period: str,
        derived_variable: int | None = None,
        vertical_variable: int | None = None,
        derived_period: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "model": "data",
            "lang": "ind",
            "domain": domain,
            "var": variable,
            "th": period,
        }
        if derived_variable is not None:
            params["turvar"] = derived_variable
        if vertical_variable is not None:
            params["vervar"] = vertical_variable
        if derived_period is not None:
            params["turth"] = derived_period
        return await self._get("list", params)

