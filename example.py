from granian import Granian
from minicli import cli, run
from pathlib import Path
from socket import gethostbyname
import threading


# As many requests at the same time. By default, granian allows hundreds of
# them, but there are only 15 SQL connections: the others would wait for one.
THREADS = 4


def serve(create, host: str, port: int):
    """Serve the application that the function creates.

    granian calls it in another process, the one that answers the requests. A
    single one: two processes can't open the same ZODB file.
    """
    Granian(
        f"{Path(__file__).resolve()}:{create.__name__}", factory=True,
        interface="wsgi", address=gethostbyname(host), port=port,
        blocking_threads=THREADS
    ).serve()


def start(app):
    app.events.lifecycle.on_init.send(app)
    return app


def routing_app():
    from routing.app import app
    return start(app)


def traject_app():
    from traject.app import app
    return start(app)


def zodb_app():
    from zodb.app import app
    return start(app)


def zodb_async_app():
    from zodb_async.app import app
    return start(app)


def graphql_app():
    from gql.app import app
    return start(app)


def upload_app():
    from fileupload.app import app
    return start(app)


def jobs_app():
    from jobs.app import app
    return start(app)


def websockets_app():
    from ws.app import app, websocket_runner
    start(app)
    wst = threading.Thread(target=websocket_runner)
    wst.daemon = True
    wst.start()
    return app


def all_apps():
    from wolf.app.nodes import Mapping

    return Mapping({
        "/routing": routing_app(),
        "/upload": upload_app(),
        "/graphql": graphql_app(),
        "/traject": traject_app(),
        "zodb": zodb_app(),
        "/jobs": jobs_app(),
    })


@cli
def routing(host: str="0.0.0.0", port: int=8000):
    serve(routing_app, host, port)


@cli
def traject(host: str="0.0.0.0", port: int=8000):
    serve(traject_app, host, port)


@cli
def zodb(host: str="0.0.0.0", port: int=8000):
    serve(zodb_app, host, port)


@cli
def zodb_async(host: str="0.0.0.0", port: int=8000):
    serve(zodb_async_app, host, port)


@cli
def graphql(host: str="0.0.0.0", port: int=8000):
    serve(graphql_app, host, port)


@cli
def upload(host: str="0.0.0.0", port: int=8000):
    serve(upload_app, host, port)


@cli
def jobs(host: str="0.0.0.0", port: int=8000):
    serve(jobs_app, host, port)


@cli
def websockets(host: str="0.0.0.0", port: int=8000):
    serve(websockets_app, host, port)


@cli
def all(host: str="0.0.0.0", port: int=8000):
    serve(all_apps, host, port)


if __name__ == '__main__':
    run()
