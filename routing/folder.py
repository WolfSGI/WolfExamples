import jsonschema_colander.types
from sqlmodel import Session
from authsources.identity import User
from kettu.exceptions import HTTPError
from wolf.resolvers import Params
from wolf.resolvers.routing import Router
from wolf.rendering import html, renderer
from wolf.app.services.flash import SessionMessages
from wolf.app.response import Response
from wolf_form import Form, trigger
from .models import Folder


routes = Router()


folder_schema = jsonschema_colander.types.Object.from_json(
    Folder.model_json_schema(), config={
        "": {
            "exclude": ("id", "author_id")
        },
    }
)


def edit_folder(user, folder):
    """Only the author of a folder adds documents to it."""
    return user.id == folder.author_id


def with_folder(handler):
    """Give the folder of the URL to a view, as its context.

    The menu receives it too, with the layout.
    """
    def finder(request):
        folder_id = request.get(Params)['folder_id']
        folder = request.get(Session).get(Folder, folder_id)
        if folder is None:
            raise HTTPError(404)
        return handler(request, context=folder)
    return finder


@routes.register('/folders/new', name="folder_create")
class CreateFolder(Form):

    def get_schema(self, request, *, context=None):
        return folder_schema()

    @trigger(name='add', title='Add new folder')
    def add(self, request, data, *, context):
        form = self.get_form(request, context=context)
        appstruct = form.validate(data)
        sqlsession = request.get(Session)
        user = request.get(User)
        sqlsession.add(Folder(author_id=user.id, **appstruct))

        flash = request.get(SessionMessages)
        flash.add('Folder created.', type="info")
        return Response.redirect(request.application_uri)


@routes.register(
    '/folders/{folder_id}', name="folder_view", pipeline=(with_folder,))
@html
@renderer(template='views/folder')
def folder_view(request, *, context: Folder):
    return {
        "folder": context,
    }
