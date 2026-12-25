import pytest
from mailbox import Maildir


EXAMPLE = ("routing",)
EMAIL = "bob@example.com"
PASSWORD = "secret"


def menu(page):
    return [link.text.strip() for link in page.html.select("nav.navbar a")]


def register(client, **values):
    form = client.get("/register").form
    values = {
        "name": "Bob", "email": EMAIL, "age": "42",
        "password": PASSWORD, "password-confirm": PASSWORD, **values
    }
    for name, value in values.items():
        form[name] = value
    return form.submit("login")


def login(client, password=PASSWORD, email=EMAIL):
    form = client.get("/login").form
    form["username"] = email
    form["password"] = password
    return form.submit("login")


@pytest.fixture
def user(client):
    """The browser of someone who is logged in."""
    register(client)
    login(client).follow()
    return client


def test_anonymous_is_sent_to_the_login_page(client):
    response = client.get("/", status=303)
    assert response.location == "/login"

    page = response.follow()
    page.mustcontain("Not logged in.", "I show up only on the Login page.")
    assert [link.text.strip() for link in page.html.select("nav a")] == [
        "Login", "Register"]


def test_page_resources(client):
    page = client.get("/login").html
    urls = [link["href"] for link in page.select("link[rel=stylesheet]")]
    assert [url.rsplit("/", 1)[1] for url in urls] == [
        "bootstrap.min.css", "bootstrap-icons.css"]

    # The form needs its own scripts, which the application serves.
    scripts = [
        script["src"] for script in page.select("head script")
        if script["src"].startswith("http://localhost/static/")]
    assert scripts
    for script in scripts:
        client.get(script, status=200)


def test_static_files(client):
    assert client.get(
        "/static/example/favicon.ico").content_type.startswith("image/")
    client.get("/static/example/unknown.jpg", status=404)


def test_register_and_login(client):
    assert register(client).location == "http://localhost"
    login(client, password="wrong").mustcontain(
        "Login failed.", "Not logged in.")

    page = login(client).follow()
    page.mustcontain(
        "Logged in.", "You are logged in as 1", "have any folders yet")
    assert [link.text.strip() for link in page.html.select("nav a")] == [
        "Logout"]
    # A message is shown once.
    assert "Logged in." not in client.get("/")


@pytest.mark.parametrize("values, error", (
    ({"email": "bob"}, "Invalid email address"),
    ({"age": "17"}, "You need to be at least 18 years old"),
    ({"password": "abc", "password-confirm": "abc"},
     "Shorter than minimum length 5"),
    ({"password-confirm": "other"}, "Password did not match confirm"),
))
def test_register_validation(client, values, error):
    register(client, **values).mustcontain(error)
    login(client).mustcontain("Login failed.")


def test_register_twice(client):
    register(client)
    register(client).mustcontain("Email already in use.")


def test_forms_need_their_token(client):
    form = client.get("/register").form
    form["csrf_token"] = "altered"
    form["name"] = "Bob"
    response = form.submit("login")
    response.mustcontain("This form has expired")
    assert response.form["name"].value == "Bob"

    register(client)
    login(client).follow().mustcontain("Logged in.")


def test_logout(user):
    user.get("/logout", status=303)
    assert user.get("/", status=303).location == "/login"


def test_folders_and_documents(user):
    page = user.get("/").click("Add new folder")
    page.form["name"] = "Reports"
    page = page.form.submit("add").follow()
    page.mustcontain("Folder created.")

    page = page.click("Reports")
    page.mustcontain("have any documents yet")

    page = page.click("Add new document")
    page.form["title"] = "First report"
    page.form["text"] = "Some <b>text</b>."
    page.form.submit("add").follow()

    page = user.get("/folders/1").click("First report")
    page.mustcontain(
        "First report", "Some &lt;b&gt;text&lt;/b&gt;.", no="<b>text</b>")
    page.click("Reports").mustcontain("First report")


def test_only_the_author_adds_documents(user):
    form = user.get("/folders/new").form
    form["name"] = "Reports"
    form.submit("add")
    assert menu(user.get("/folders/1")) == [
        "Add new document", "Logout"]
    document = user.get("/folders/1/new", status=200).form
    document["title"] = "First report"
    document["text"] = "Some text."

    # Someone else sees the folder, without the link.
    user.get("/logout")
    register(user, email="ana@example.com")
    login(user, email="ana@example.com").follow()
    assert menu(user.get("/folders/1", status=200)) == ["Logout"]
    user.get("/folders/1/new", status=403)
    document.submit("add", status=403)

    # `NoAnonymous` leads to the login page before the rule is called.
    user.get("/logout")
    response = user.get("/folders/1/new", status=303)
    assert response.location == "/login"

    login(user).follow()
    user.get("/folders/1").mustcontain("have any documents yet")


def test_unknown_folder(user):
    user.get("/folders/1", status=404)
    user.get("/folders/1/new", status=404)


def test_folder_validation(user):
    user.get("/folders/new").form.submit("add").mustcontain("Required")
    user.get("/").mustcontain("have any folders yet")


def test_test_pages_are_public(client):
    client.get("/test/ondemand").mustcontain("I got the root : Application")

    bare = client.get("/test/bare")
    bare.mustcontain("This is my bare view", no="<nav")

    assert client.get("/test/json").json == {"key": "value"}


@pytest.mark.parametrize("accept, content_type", (
    ("application/json", "application/json"),
    ("text/html", "text/html"),
))
def test_negotiation(client, accept, content_type):
    response = client.get("/test/negotiate", headers={"Accept": accept})
    assert response.content_type == content_type


def test_view_pipeline(client):
    client.get("/test/filtered").mustcontain("This is my filtered view")
    assert client.get("/test/filtered?die=1").text == "ouch, I died"


def test_error(client):
    # The message of the exception is not for the client.
    client.get("/test/error", status=500).mustcontain(no="Damn")


def test_mailer(client, tmp_path):
    client.get("/test/mailer").mustcontain("I sent an email.")
    message, = Maildir(tmp_path / "examples" / "routing" / "test.mail")
    assert message["To"] == "toto@test.com"
    assert message["Subject"] == "Test"
