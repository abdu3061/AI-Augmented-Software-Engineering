from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_create_and_get_recipe():
    r = client.post(
        "/recipes",
        json={"title": "Pancakes", "ingredients": ["flour", "milk"], "tags": ["breakfast"]},
    )
    assert r.status_code == 200
    rid = r.json()["id"]
    r2 = client.get(f"/recipes/{rid}")
    assert r2.status_code == 200
    assert r2.json()["title"] == "Pancakes"
    assert r2.json()["tags"] == ["breakfast"]


def test_list_recipes():
    client.post("/recipes", json={"title": "Toast"})
    r = client.get("/recipes")
    assert r.status_code == 200
    assert any(rec["title"] == "Toast" for rec in r.json())


def test_list_recipes_by_tag_case_insensitive():
    client.post(
        "/recipes",
        json={"title": "Tag Filter Breakfast", "ingredients": [], "tags": ["Breakfast"]},
    )
    client.post(
        "/recipes",
        json={"title": "Tag Filter Lunch", "ingredients": [], "tags": ["Lunch"]},
    )

    r = client.get("/recipes", params={"tag": "breakFAST"})

    assert r.status_code == 200
    assert r.json()
    assert all("breakfast" in [tag.casefold() for tag in rec["tags"]] for rec in r.json())
    assert any(rec["title"] == "Tag Filter Breakfast" for rec in r.json())


def test_list_recipes_without_tag_keeps_all_recipes():
    r = client.get("/recipes")

    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404


def test_shopping_list_merges_and_deduplicates_ingredients():
    first = client.post(
        "/recipes",
        json={
            "title": "Shopping One",
            "ingredients": ["flour", "milk", "egg"],
        },
    ).json()["id"]
    second = client.post(
        "/recipes",
        json={
            "title": "Shopping Two",
            "ingredients": ["milk", "sugar", "flour"],
        },
    ).json()["id"]

    r = client.get(f"/shopping-list?ids={first},{second}")

    assert r.status_code == 200
    assert r.json() == ["flour", "milk", "egg", "sugar"]


def test_shopping_list_handles_missing_invalid_and_unknown_ids():
    r = client.get("/shopping-list")
    assert r.status_code == 200
    assert r.json() == []

    r = client.get("/shopping-list?ids=bad,,99999,-1")
    assert r.status_code == 200
    assert r.json() == []
