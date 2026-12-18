def test_crud(client):
    created = client.post("/api/memories", json={"content": " Gosta de RPG "})
    assert created.status_code == 201
    memory = created.json()
    assert (memory["content"], memory["source"]) == ("Gosta de RPG", "manual")

    url = f"/api/memories/{memory['id']}"
    assert client.patch(url, json={"content": "Ama RPG"}).json()["content"] == "Ama RPG"
    assert [item["content"] for item in client.get("/api/memories").json()] == ["Ama RPG"]
    assert client.delete(url).status_code == 204
    assert client.get("/api/memories").json() == []


def test_missing_memory_is_404(client):
    url = "/api/memories/00000000-0000-0000-0000-000000000000"
    assert client.patch(url, json={"content": "x"}).status_code == 404
    assert client.delete(url).status_code == 404


def test_rejects_invalid_content(client):
    assert client.post("/api/memories", json={"content": ""}).status_code == 422
    assert client.post("/api/memories", json={"content": "a" * 501}).status_code == 422
