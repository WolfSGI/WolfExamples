import deform
import jsonschema_colander.types
from sqlmodel import Session
from authsources.identity import User
from wolf.abc.resolvers import Params
from wolf.abc.resolvers.routing import Router
from wolf.app.render import html, renderer
from wolf.app.services.flash import SessionMessages
from wolf.app.response import Response
from wolf_form import Form, trigger
from .models import Document


routes = Router()


document_schema = jsonschema_colander.types.Object.from_json(
    Document.model_json_schema(), config={
        "": {
            "exclude": ("id", "author_id", "folder_id")
        },
    }
)


@routes.register('/folders/{folder_id}/new', name="document_create")
class CreateDocument(Form):

    def get_schema(self, request, *, context=None):
        schema = document_schema()
        schema['text'].widget = deform.widget.TextAreaWidget()
        return schema

    @trigger(name='add', title='Add new document')
    def add(self, request, data, *, context):
        form = self.get_form(request, context=context)
        appstruct = form.validate(data)

        sqlsession = request.get(Session)
        params = request.get(Params)
        user = request.get(User)
        sqlsession.add(
            Document(
                author_id=user.id,
                folder_id=params['folder_id'],
                **appstruct
            )
        )
        flash = request.get(SessionMessages)
        flash.add('Folder created.', type="info")
        return Response.redirect(request.application_uri)


@routes.register(
    '/folders/{folder_id}/browse/{document_id}', name="document_view")
@html
@renderer(template='views/document')
def document_view(request):
    sqlsession = request.get(Session)
    params = request.get(Params)
    document = sqlsession.get(Document, params['document_id'])
    return {
        "document": document,
    }
