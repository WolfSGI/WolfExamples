import http_session_file
import pathlib
from authsources.sources.mapping import DictSource, Login, Fetch
from html_resources.resources import JSResource, CSSResource
from html_resources.store import Filestore, Repository
from wolf.resolvers.traversing import PublicationRoot
from wolf.app import Application
from wolf.app.middlewares import HTTPSession, NoAnonymous
from wolf.resolvers.traversing import TraversingResolver
from wolf.app.services.auth import SessionAuthenticator
from wolf.app.services.flash import Flash
from wolf.app.services.resources import ResourceManager
from wolf.rendering.templates import Templates
from wolf.rendering.ui import UI
from ZODB.FileStorage import FileStorage
from ZODB import Connection, DB

from . import ui, views, resources, middleware, models  # noqa


HERE = pathlib.Path(__file__).parent.resolve()


libraries = Repository()
libraries.add(
    Filestore.from_package_directory(
        'deform:static',
        'deform:static'
    )
)
libraries.add(resources.static)
libraries.add(resources.my_super_lib)
libraries.add(resources.my_lib)


app = Application(
    resolver=TraversingResolver(views=views.views),
    middlewares=(
        middleware.TransactionMiddleware(),
        HTTPSession(
            store=http_session_file.FileStore(
                HERE / 'sessions', 3000
            ),
            secret="secret",
            salt="salt",
            cookie_name="cookie_name",
            secure=False,
            TTL=3000
        ),
        NoAnonymous(
            login_url='/login',
            allowed_urls={'/public'}
        )
    )
)

app.use(
    ResourceManager(libraries, '/static'),
    middleware.ZODB(db=DB(
        FileStorage(str(HERE / "example.fs"))
    )),
    Flash(),
    SessionAuthenticator(
        sources={
            "example": DictSource(
                {
                    "christopher": {
                        "password": "test"
                    }
                },
                title="Basic auth source",
                description="Basic auth source",
                actions=(Login, Fetch)
            ),
        },
        user_key="user"
    ),
    UI(
        slots=ui.slots,
        subslots=ui.subslots,
        layouts=ui.layouts,
        templates=Templates('templates'),
        resources=[
            CSSResource(
                "/bootstrap@5.0.2/dist/css/bootstrap.min.css",
                root="https://cdn.jsdelivr.net/npm",
                integrity="sha384-EVSTQN3/azprG1Anm3QDgpJLIm9Nao0Yz1ztcQTwFspd3yD65VohhpuuCOmLASjC",  # noqa
                crossorigin="anonymous"
            ),
            CSSResource(
                "/bootstrap-icons@1.11.1/font/bootstrap-icons.css",
                root="https://cdn.jsdelivr.net/npm",
                integrity="sha384-4LISF5TTJX/fLmGSxO53rV4miRxdg84mZsxmO8Rx5jGtp/LbrixFETvWa5a6sESd",  # noqa
                crossorigin="anonymous"
            ),
            JSResource(
                "/bootstrap@5.0.2/dist/js/bootstrap.bundle.min.js",
                root="https://cdn.jsdelivr.net/npm",
                bottom=True,
                integrity="sha384-MrcW6ZMFYlzcLA8Nl+NtUVF0sA7MsXsP1UyJoMp4YLEuNSfAP+JcXn/tWtIaxVXM",  # noqa
                crossorigin="anonymous"
            ),
            JSResource(
                "/jquery-3.7.1.min.js",
                root="https://code.jquery.com",
                integrity="sha256-/JqT3SQfawRcv/BIHPThkBvs0OEvtFFmqPF/lYI/Cxo=",  # noqa
                crossorigin="anonymous"
            )
        ]
    )
)


def zodb_root(svcs_container):
    connection = svcs_container.get(Connection)
    root = connection.root()
    if "app" not in root:
        app = models.ApplicationRoot()
        folder1 = app["folder"] = models.Folder()
        folder2 = app["chris_folder"] = models.Folder(editors=('christopher',))
        folder1["doc1"] = models.Document(
            name="whatever",
            content="This is document 1"
        )
        folder2["doc2"] = models.Document(
            name="whatever",
            content="This is document 1"
        )
        root['app'] = app
    return root['app']


app.services.register_factory(PublicationRoot, zodb_root)
