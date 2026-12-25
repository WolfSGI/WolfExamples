import threading
import pytest
from webtest import TestApp
from websockets.sync.client import connect
from websockets.sync.server import serve


@pytest.fixture
def app(examples, monkeypatch):
    # The command also runs the websocket server, on a fixed port.
    monkeypatch.setattr(threading.Thread, "start", lambda thread: None)
    app = examples("websockets", "ws")
    monkeypatch.undo()
    return app


def test_page(app):
    page = TestApp(app).get("/")
    assert page.content_type == "text/html"
    page.mustcontain('new WebSocket("ws://localhost:9999")')


def test_websocket(app):
    with serve(app.handler, "localhost", 0) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            port = server.socket.getsockname()[1]
            with connect(f"ws://localhost:{port}/chat") as websocket:
                for message in ("Hello", "Bye"):
                    websocket.send(message)
                    answer = websocket.recv(timeout=5)
                    assert answer.endswith(f"responds: {message}.")
        finally:
            server.shutdown()
            thread.join()
