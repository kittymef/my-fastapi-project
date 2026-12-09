from fastapi.testclient import TestClient

from todo_app.main import app as todo_app
from shorturl_app.main import app as shorturl_app


def test_todo_crud(monkeypatch, tmp_path):
    monkeypatch.setenv("TODO_DATA_DIR", str(tmp_path))
    with TestClient(todo_app) as client:
        assert client.get("/docs").status_code == 200
        assert client.get("/items").json() == []
        response = client.post("/items", json={"title": "Learn Docker"})
        assert response.status_code == 201
        item = response.json()
        assert item["completed"] is False and item["description"] is None
        item_id = item["id"]
        assert client.get(f"/items/{item_id}").json() == item
        assert client.get("/items").json() == [item]
        response = client.put(f"/items/{item_id}", json={
            "title": "Learn FastAPI", "description": "Practice", "completed": True,
        })
        assert response.status_code == 200
        assert response.json()["completed"] is True
        assert client.delete(f"/items/{item_id}").status_code == 204
        assert client.get("/items").json() == []
        assert client.get(f"/items/{item_id}").status_code == 404
        assert client.put(f"/items/{item_id}", json={"title": "Missing"}).status_code == 404
        assert client.delete(f"/items/{item_id}").status_code == 404
        assert client.post("/items", json={"title": ""}).status_code == 422


def test_todo_persistence(monkeypatch, tmp_path):
    monkeypatch.setenv("TODO_DATA_DIR", str(tmp_path))
    with TestClient(todo_app) as client:
        item = client.post("/items", json={"title": "Keep me"}).json()
    with TestClient(todo_app) as client:
        assert client.get("/items").json() == [item]
    assert (tmp_path / "todo.db").is_file()


def test_shorturl_endpoints(monkeypatch, tmp_path):
    monkeypatch.setenv("SHORTURL_DATA_DIR", str(tmp_path))
    url = "https://example.com/articles/fastapi"
    with TestClient(shorturl_app) as client:
        assert client.get("/docs").status_code == 200
        response = client.post("/shorten", json={"url": url})
        assert response.status_code == 201
        info = response.json()
        assert info["full_url"] == url
        short_id = info["short_id"]
        assert info["short_url"].endswith(f"/{short_id}")
        assert client.get(f"/stats/{short_id}").json() == info
        redirect = client.get(f"/{short_id}", follow_redirects=False)
        assert redirect.status_code == 307
        assert redirect.headers["location"] == url
        assert client.get("/missing").status_code == 404
        assert client.get("/stats/missing").status_code == 404
        assert client.post("/shorten", json={"url": "not a URL"}).status_code == 422
        assert client.post("/shorten", json={"url": "file:///etc/passwd"}).status_code == 422


def test_shorturl_persistence(monkeypatch, tmp_path):
    monkeypatch.setenv("SHORTURL_DATA_DIR", str(tmp_path))
    with TestClient(shorturl_app) as client:
        info = client.post("/shorten", json={"url": "https://example.com/"}).json()
    with TestClient(shorturl_app) as client:
        assert client.get(f"/stats/{info['short_id']}").json() == info
    assert (tmp_path / "shorturl.db").is_file()
