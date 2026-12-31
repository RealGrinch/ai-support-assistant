from httpx import ASGITransport, AsyncClient

from support_assistant.api.app import create_app
from support_assistant.container import AppContainer


async def test_ask_endpoint(container: AppContainer) -> None:
    app = create_app(container)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["indexed_chunks"] > 0

        response = await client.post(
            "/ask",
            json={"question": "How long does city delivery take?", "session_id": "web-1"},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["session_id"] == "web-1"
        assert payload["answer"]
        assert payload["refused"] is False
        assert payload["sources"]


async def test_ask_validation(container: AppContainer) -> None:
    app = create_app(container)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/ask", json={"question": ""})
        assert response.status_code == 422
