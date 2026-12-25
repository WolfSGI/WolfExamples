import pytest
from webtest import TestApp
from wolf.app.nodes import Mapping


EXAMPLE = ("traject",)


def login(client, name, password=None):
    form = client.get("/login").form
    form["username"] = name
    form["password"] = password or name
    return form.submit("login")


def menu(page):
    return [link.text.strip() for link in page.html.select("nav.navbar a")]


def create_folder(client, name="Movies"):
    form = client.get("/").click("Add new folder").form
    form["name"] = name
    return form.submit("save").follow()


def create_document(client, type, title="A document"):
    form = client.get("/folders/1/create_document").form
    form["title"] = title
    form["type"] = type
    return form.submit("save").follow()


def test_index(client):
    page = client.get("/")
    page.mustcontain("No folders created, yet")

    # In the order of their dependencies.
    scripts = [
        script["src"] for script in page.html.select("script")
        if script["src"].startswith("http://localhost/")]
    assert [script.rsplit("/", 1)[1] for script in scripts] == [
        "dep.js", "lib.js", "some.js"]
    for script in scripts:
        client.get(script, status=200)


def test_static_files(client):
    client.get("/static/misc/puppy.jpg", status=200)
    # Only the images are published.
    client.get("/static/misc/shouldntbefound.txt", status=404)


def test_create_folder(client):
    page = create_folder(client).click("Movies")
    page.mustcontain("Folder: 1, Movies", "No document created")


def test_create_folder_validation(client):
    client.get("/create_folder").form.submit("save").mustcontain("Required")
    client.get("/").mustcontain("No folders created, yet")


def test_document_types(client):
    create_folder(client)
    form = client.get("/folders/1/create_document").form
    assert [(value, text) for value, _, text in form["type"].options] == [
        ("schema1.1.0@reha", "A representation of a movie"),
        ("schema2.1.2@reha", "A representation of a job posting"),
    ]


@pytest.mark.parametrize("type, text", (
    ("schema1.1.0@reha", "I use a schema1: schema1.1.0@reha"),
    ("schema2.1.2@reha", "I use a schema2: schema2.1.2@reha"),
))
def test_view_depends_on_the_type(client, type, text):
    create_folder(client)
    create_document(client, type)
    page = client.get("/folders/1").click("A document")
    page.mustcontain(text)
    # With the breadcrumbs.
    page.click("^Movies$").mustcontain("Folder: 1, Movies")


def test_login(client):
    assert menu(client.get("/")) == ["Login"]
    login(client, "ana", "wrong").mustcontain("Login failed.")
    page = login(client, "ana").follow()
    page.mustcontain("Logged in.")
    assert menu(page) == ["Logout"]
    assert menu(page.click("Logout").follow()) == ["Login"]


def test_only_some_users_edit_a_document(client):
    create_folder(client)
    create_document(client, "schema2.1.2@reha")
    url = "/folders/1/documents/1"

    assert menu(client.get(url)) == ["Login"]
    client.get(f"{url}/edit", status=401)

    login(client, "bob")
    page = client.get(url)
    assert menu(page) == ["Edit", "Logout"]
    form = page.click("Edit").form
    for name in ("title", "company", "location", "description"):
        form[name] = "Bread"

    # The form is protected too, not only its page.
    client.get("/logout")
    form.submit("save", status=401)

    login(client, "ana")
    assert menu(client.get(url)) == ["Logout"]
    client.get(f"{url}/edit", status=403)
    form.submit("save", status=403)


def test_edit_document(client):
    login(client, "bob")
    create_folder(client)
    create_document(client, "schema2.1.2@reha")
    values = {
        "title": "Baker", "company": "The Bakery",
        "location": "Paris", "description": "Bread.",
    }
    form = client.get("/folders/1/documents/1/edit").form
    for name, value in values.items():
        form[name] = value
    response = form.submit("save", status=303)
    response.follow().mustcontain("I use a schema2")

    # What was saved is proposed again.
    form = client.get("/folders/1/documents/1/edit").form
    assert {name: form[name].value for name in values} == values


def test_edit_document_under_a_prefix(examples):
    # As `example.py all` does. The redirection stays in the application.
    client = TestApp(Mapping({"/traject": examples("traject")}))
    form = client.get("/traject/login").form
    form["username"] = form["password"] = "bob"
    form.submit("login")
    form = client.get("/traject/create_folder").form
    form["name"] = "Movies"
    form.submit("save").follow().click("Movies").mustcontain("Folder: 1")
    form = client.get("/traject/folders/1/create_document").form
    form["title"] = "A document"
    form["type"] = "schema2.1.2@reha"
    form.submit("save")

    form = client.get("/traject/folders/1/documents/1/edit").form
    for name in ("title", "company", "location", "description"):
        form[name] = "Bread"
    response = form.submit("save", status=303)
    assert response.location == (
        "http://localhost/traject/folders/1/documents/1")
    response.follow().mustcontain("I use a schema2")


def test_edit_document_validation(client):
    login(client, "ana")
    create_folder(client)
    create_document(client, "schema1.1.0@reha")
    form = client.get("/folders/1/documents/1/edit").form
    form.submit("save", status=200).mustcontain("Required")


def test_not_found(client):
    client.get("/folders/1", status=404)
    create_folder(client)
    client.get("/folders/1/documents/1", status=404)

    # A document is only in its own folder.
    create_folder(client, "Jobs")
    create_document(client, "schema1.1.0@reha")
    client.get("/folders/1/documents/1", status=200)
    client.get("/folders/2/documents/1", status=404)
