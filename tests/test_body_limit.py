from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from backend.body_limit import BodyLimitMiddleware


def make_client():
    app = FastAPI()

    app.add_middleware(
        BodyLimitMiddleware,
        max_bytes=100,
    )

    @app.post("/upload")
    async def upload(request: Request):
        body = await request.body()
        return {"size": len(body)}

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return TestClient(app)


def test_small_body():
    with make_client() as client:
        response = client.post(
            "/upload",
            content=b"x" * 50,
        )
        assert response.status_code == 200
        assert response.json()["size"] == 50


def test_exact_body_limit():
    with make_client() as client:
        response = client.post(
            "/upload",
            content=b"x" * 100,
        )
        assert response.status_code == 200


def test_oversized_body():
    with make_client() as client:
        response = client.post(
            "/upload",
            content=b"x" * 101,
        )
        assert response.status_code == 413


def test_false_content_length():
    with make_client() as client:
        response = client.post(
            "/upload",
            content=b"x" * 200,
            headers={"Content-Length": "10"},
        )
        assert response.status_code == 413


def test_get_unaffected():
    with make_client() as client:
        assert client.get("/health").status_code == 200
