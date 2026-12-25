import pytest
from kettu.exceptions import HTTPError
from transaction import Transaction
from webtest.app import TestRequest as EnvironBuilder
from wolf.app.request import Request
from wolf.app.response import Response
from ZODB import Connection


EXAMPLE = ("zodb",)


def login(client, password="test"):
    form = client.get("/login").form
    form["username"] = "christopher"
    form["password"] = password
    return form.submit("login")


@pytest.fixture
def user(client):
    """The browser of someone who is logged in."""
    login(client).follow()
    return client


@pytest.mark.parametrize("path", ("/", "/folder", "/folder/doc1", "/fail"))
def test_anonymous_is_sent_to_the_login_page(client, path):
    response = client.get(path, status=303)
    assert response.location == "/login"
    response.follow().mustcontain("Not logged in.")


def test_login(client):
    login(client, password="wrong").mustcontain(
        "Login failed.", "Not logged in.")
    login(client).follow().mustcontain(
        "Logged in.", "You are logged in as christopher")


def test_logout(user):
    response = user.get("/logout", status=303)
    assert response.location == "http://localhost"
    assert user.get("/", status=303).location == "/login"


def test_browse(user):
    page = user.get("/")
    page.mustcontain("Folder: Root")
    page = page.click("^\\s*folder\\s*$")
    page.mustcontain("Folder: folder")
    page = page.click("doc1")
    page.mustcontain("This is document whatever")
    # With the breadcrumbs.
    page.click("^folder$").mustcontain("Folder: folder")


def test_local_permissions(user):
    user.get("/chris_folder").mustcontain(
        "You are logged in as christopher (local editor)")
    user.get("/folder").mustcontain(no="local editor")


def test_document_resources(user):
    scripts = [
        script["src"] for script in user.get("/folder/doc1").html.select(
            "script") if script["src"].startswith("http://localhost/")]
    assert [script.rsplit("/", 1)[1] for script in scripts] == [
        "dep.js", "lib.js", "some.js"]
    for script in scripts:
        user.get(script, status=200)


def test_static_files(client):
    client.get("/static/misc/puppy.jpg", status=200)
    # Only the images are published.
    client.get("/static/misc/shouldntbefound.txt", status=404)


def test_not_found(user):
    user.get("/unknown", status=404)
    user.get("/folder/unknown", status=404)


def test_failures(user):
    # The message of the exception is not for the client.
    user.get("/fail", status=500).mustcontain(no="I am so failing")
    user.get("/folder/fail2", status=400)
    # The next request is not affected.
    user.get("/folder", status=200)


@pytest.fixture
def call(client):
    """Execute a function in a transaction, with the services."""
    from zodb.middleware import TransactionMiddleware

    def call(handler):
        request = Request(EnvironBuilder.blank("/").environ)
        with request.open(client.app.services):
            return TransactionMiddleware()(handler)(request)
    return call


def read(request):
    return request.get(Connection).root().get("key")


@pytest.mark.parametrize("status", (200, 400))
def test_transaction(call, status):
    def write(request):
        request.get(Connection).root()["key"] = "value"
        return Response(status)

    assert call(write).status == status
    assert call(read) == "value"


def test_doomed_transaction(call):
    def write(request):
        request.get(Connection).root()["key"] = "value"
        request.get(Transaction).doom()
        return Response(200)

    assert call(write).status == 200
    assert call(read) is None


@pytest.mark.parametrize("error", (RuntimeError("A mistake."), HTTPError(400)))
def test_transaction_error(call, error):
    def write(request):
        request.get(Connection).root()["key"] = "value"
        raise error

    with pytest.raises(type(error)):
        call(write)
    assert call(read) is None
