from __future__ import annotations

from typing import Any
import time

import httpx
from fastapi import HTTPException


def _normalize_api_url(api_url: str) -> str:
    return api_url.rstrip("/")


def _build_headers(api_key: str, app_key: str) -> dict[str, str]:
    return {
        "DD-API-KEY": api_key,
        "DD-APPLICATION-KEY": app_key,
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


async def test_datadog_credentials(api_url: str, api_key: str, app_key: str) -> dict[str, Any]:
    """Valida API key e APP key executando uma chamada leve na API de monitores."""
    base_url = _normalize_api_url(api_url)
    headers = _build_headers(api_key, app_key)
    url = f"{base_url}/api/v1/monitor/search"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=headers, params={"query": "", "per_page": 1, "page": 0})
    except httpx.RequestError as exc:
        raise HTTPException(status_code=400, detail=f"Falha ao conectar na API Datadog: {exc}") from exc

    if response.status_code in (401, 403):
        raise HTTPException(status_code=400, detail="Credenciais Datadog inválidas ou sem permissão para consultar monitores.")
    if response.status_code >= 400:
        detail = response.text[:500]
        raise HTTPException(status_code=400, detail=f"Erro ao validar Datadog ({response.status_code}): {detail}")

    body = response.json() if response.content else {}
    return {
        "status": "ok",
        "api_url": base_url,
        "monitors_total": body.get("metadata", {}).get("total_count"),
    }


class DatadogApiError(RuntimeError):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class DatadogMonitorClient:
    """Cliente mínimo para criar/atualizar monitores Datadog v1.

    O portal mantém o banco como fonte da verdade. Este cliente apenas aplica o
    estado desejado já persistido em generated_monitors.
    """

    def __init__(self, *, api_url: str, api_key: str, app_key: str, org_url: str | None = None, timeout: float = 20.0):
        self.api_url = _normalize_api_url(api_url)
        self.org_url = org_url.rstrip("/") if org_url else None
        self.headers = _build_headers(api_key, app_key)
        self.timeout = timeout

    def _request(self, method: str, path: str, *, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.api_url}{path}"
        # Busca/comparação de muitos monitores pode atingir os limites Datadog.
        # Retry apenas em chamadas idempotentes; nunca repetir POST de criação.
        for attempt in range(4):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.request(method, url, headers=self.headers, json=json_body)
            except httpx.RequestError as exc:
                if method in ('GET','PUT') and attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
                raise DatadogApiError(0, f"Falha ao conectar na API Datadog: {exc}") from exc
            if response.status_code in (429,500,502,503,504) and method in ('GET','PUT') and attempt < 3:
                delay = response.headers.get('Retry-After', '')
                try:
                    pause = min(30, max(1, float(delay)))
                except (ValueError, TypeError):
                    pause = min(20, 2 ** attempt)
                time.sleep(pause)
                continue
            break
        if response.status_code in (401, 403):
            raise DatadogApiError(response.status_code, "Credenciais Datadog inválidas ou sem permissão para gerenciar monitores.")
        if response.status_code >= 400:
            detail = response.text[:1000]
            raise DatadogApiError(response.status_code, f"Erro Datadog {response.status_code}: {detail}")
        return response.json() if response.content else {}

    @staticmethod
    def build_monitor_payload(
        *,
        name: str,
        monitor_type: str,
        query: str,
        message: str,
        tags: list[str] | None = None,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": name,
            "type": monitor_type,
            "query": query,
            "message": message,
            "tags": tags or [],
        }
        if options is not None:
            payload["options"] = options
        return payload

    def create_monitor(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/monitor", json_body=payload)

    def update_monitor(self, monitor_id: str | int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/api/v1/monitor/{monitor_id}", json_body=payload)

    def delete_monitor(self, monitor_id: str | int) -> dict[str, Any]:
        return self._request("DELETE", f"/api/v1/monitor/{monitor_id}")

    def get_monitor(self, monitor_id: str | int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/monitor/{monitor_id}")

    def find_cutover_downtimes(self, marker: str, tag: str) -> list[str]:
        ids: list[str] = []
        offset = 0
        page_size = 30
        for _ in range(1000):
            params = httpx.QueryParams({'current_only': 'true', 'page[limit]': page_size, 'page[offset]': offset})
            result = self._request("GET", f"/api/v2/downtime?{params}")
            entries = result.get("data")
            if not isinstance(entries, list):
                raise DatadogApiError(0, "Resposta inválida ao listar manutenções.")
            for entry in entries:
                attributes = entry.get("attributes", {})
                tags = attributes.get("monitor_identifier", {}).get("monitor_tags")
                if attributes.get("message") == marker and tags == [tag] and entry.get("id"):
                    ids.append(entry["id"])
            if len(entries) < page_size:
                return ids
            offset += len(entries)
        raise DatadogApiError(0, "Limite de paginação das manutenções excedido.")

    def schedule_cutover_downtime(self, marker: str, tag: str) -> str:
        body = {"data": {"type": "downtime", "attributes": {
            "message": marker, "scope": "*", "monitor_identifier": {"monitor_tags": [tag]},
            "schedule": {}, "mute_first_recovery_notification": True, "notify_end_states": [],
        }}}
        result = self._request("POST", "/api/v2/downtime", json_body=body)
        downtime_id = result.get("data", {}).get("id")
        if not downtime_id:
            raise DatadogApiError(0, "Datadog retornou uma manutenção sem ID.")
        return downtime_id

    def cancel_cutover_downtime(self, downtime_id: str) -> None:
        from urllib.parse import quote
        try:
            self._request("DELETE", "/api/v2/downtime/" + quote(downtime_id, safe=""))
        except DatadogApiError as exc:
            if exc.status_code != 404:
                raise

    def search_managed_monitors(self, page_size: int = 100) -> list[dict[str, Any]]:
        """Paginação completa; erro em qualquer página aborta a reconciliação da org.

        Nunca presumir monitor ausente a partir de uma listagem parcial.
        """
        results: list[dict[str, Any]] = []
        page = 0
        while True:
            query = 'tag:"managed_by:rabbitmq-monitor-portal"'
            path = f'/api/v1/monitor/search?{httpx.QueryParams({"query": query, "page": page, "per_page": page_size})}'
            data = self._request('GET', path)
            batch = data.get('monitors')
            if not isinstance(batch, list):
                raise DatadogApiError(0, 'Resposta de busca Datadog sem campo monitors (listagem incompleta).')
            results.extend(batch)
            metadata = data.get('metadata') or {}
            total = metadata.get('total_count')
            if len(batch) < page_size:
                if isinstance(total, int) and len(results) < total:
                    raise DatadogApiError(0, 'Paginação incompleta de monitores Datadog.')
                break
            page += 1
            if page > 100000:
                raise DatadogApiError(0, 'Limite de páginas excedido na busca de monitores.')
        return results

    # Integração Webhooks v1: nomes identificam cada endpoint.
    def get_webhook(self, name: str) -> dict[str, Any]:
        from urllib.parse import quote
        return self._request('GET', '/api/v1/integration/webhooks/configuration/webhooks/' + quote(name, safe=''))

    def create_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request('POST', '/api/v1/integration/webhooks/configuration/webhooks', json_body=payload)

    def update_webhook(self, name: str, payload: dict[str, Any]) -> dict[str, Any]:
        from urllib.parse import quote
        return self._request('PUT', '/api/v1/integration/webhooks/configuration/webhooks/' + quote(name, safe=''), json_body=payload)

    def monitor_url(self, monitor_id: str | int) -> str:
        if self.org_url:
            return f"{self.org_url}/monitors/{monitor_id}"
        if "api." in self.api_url:
            return f"{self.api_url.replace('api.', 'app.', 1)}/monitors/{monitor_id}"
        return f"{self.api_url}/monitors/{monitor_id}"
