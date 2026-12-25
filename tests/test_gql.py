import pytest


EXAMPLE = ("graphql", "gql")

ADD_AUTHOR = """mutation {
  addAuthor(email: "john@test.com", name: "John", age: 45) { id }
}"""

ADD_DOCUMENT = """mutation {
  addDocument(
    authorId: 1, title: "Some report", category: "boring", text: "blah."
  ) { id }
}"""

DOCUMENTS = """query Documents($category: String) {
  documents(category: $category) { title author { name } }
}"""


def execute(client, path, query, **variables):
    return client.post_json(
        path, {"query": query, "variables": variables}).json


@pytest.fixture
def content(client):
    assert execute(client, "/authors", ADD_AUTHOR) == {
        "data": {"addAuthor": {"id": 1}}}
    assert execute(client, "/documents", ADD_DOCUMENT) == {
        "data": {"addDocument": {"id": 1}}}


@pytest.mark.parametrize("path", ("/authors", "/documents"))
def test_graphiql(client, path):
    response = client.get(path, headers={"Accept": "text/html"})
    assert response.content_type == "text/html"
    response.mustcontain("<html", "GraphiQL")


def test_authors(client, content):
    query = "{ authors { name age documents { title } } }"
    assert execute(client, "/authors", query) == {"data": {"authors": [
        {"name": "John", "age": 45, "documents": [{"title": "Some report"}]}
    ]}}


@pytest.mark.parametrize("category, count", (
    (None, 1), ("", 1), ("boring", 1), ("funny", 0)
))
def test_documents(client, content, category, count):
    assert execute(client, "/documents", DOCUMENTS, category=category) == {
        "data": {"documents": count * [
            {"title": "Some report", "author": {"name": "John"}}
        ]}}


def test_query_with_get(client, content):
    response = client.get("/authors", {"query": "{ authors { name } }"})
    assert response.json == {"data": {"authors": [{"name": "John"}]}}


def test_mutation_with_get(client):
    # Following a link must not change anything.
    client.get("/authors", {"query": ADD_AUTHOR}, status=400)
    assert execute(client, "/authors", "{ authors { name } }") == {
        "data": {"authors": []}}


def test_query_error(client):
    result = execute(client, "/authors", "{ authors { unknown } }")
    assert "unknown" in result["errors"][0]["message"]


def test_malformed_request(client):
    client.post(
        "/authors", "{", content_type="application/json", status=400)
