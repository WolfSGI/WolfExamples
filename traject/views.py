from html import escape
import colander
import deform
import jsonschema_colander.types

from autorouting import matchers
from hamcrest import equal_to
from sqlmodel import Session as SQLSession, select
from wolf.resolvers.traject import ViewRegistry
from wolf.app import Application
from wolf.app.decorators import ondemand
from wolf.rendering import html, renderer
from wolf.app.response import Response
from wolf_form import Form, trigger
from permissions import requires

from .models import Folder, Document
from .store import Stores, SchemaKey
from .resources import somejs


registry = ViewRegistry()


@registry.register(Application, '/', name="view")
@html(resources=[somejs])
@renderer(template='views/index')
def root_index(request, *, context: Application):
    sqlsession = request.get(SQLSession)
    query = select(Folder)
    folders = sqlsession.exec(query).all()
    return {
        'context': context,
        'folders': folders,
    }


@registry.register(Folder, '/', name="view")
@html
@renderer(template='views/folder')
@ondemand
def folder_index(sqlsession: SQLSession, *, context: Folder):
    query = select(Document).filter(Document.folder_id == context.id)
    documents = sqlsession.exec(query).all()
    return {
        'context': context,
        'documents': documents,
    }


@registry.register(Application, '/create_folder', name='create_folder')
class CreateFolder(Form):

    def get_schema(self, request, *, context=None):
        return Folder.get_schema(exclude=("id",))

    @trigger(name='save', title='Create new folder')
    def save(self, request, data, *, context: Application):
        form = self.get_form(request, context=context)
        appstruct = form.validate(data)
        sqlsession = request.get(SQLSession)
        sqlsession.add(
            Folder(
                **appstruct
            )
        )
        return Response.redirect(request.application_uri)


@colander.deferred
def deferred_choices_widget(node, kw):
    request = kw.get("request")
    stores = request.get(Stores)
    choices = []
    for key, schema in stores['reha'].items():
        choices.append((SchemaKey("reha", *key), schema['description']))
    return deform.widget.SelectWidget(values=choices)


@registry.register(Folder, '/create_document', name='create_document')
class CreateDocument(Form):

    def get_schema(self, request, *, context=None):
        schema = Document.get_schema(
            exclude=("id", "folder_id", "content")
        )
        schema['type'].widget = deferred_choices_widget
        return schema

    @trigger(name='save', title='Create new document')
    def save(self, request, data, *, context):
        form = self.get_form(request, context=context)
        appstruct = form.validate(data)
        sqlsession = request.get(SQLSession)
        sqlsession.add(
            Document(
                **appstruct,
                folder_id=context.id
            )
        )
        return Response.redirect(request.application_uri)


def edit_document(user, document):
    """Each user edits some types of documents: see `users.py`."""
    key = SchemaKey.from_string(document.type)
    return key.schema in user.data["edits"]


@registry.register(
    Document, '/edit', name="edit", pipeline=(requires(edit_document),))
class EditDocument(Form):

    def get_schema(self, request, *, context=None):
        stores = request.get(Stores)
        key = SchemaKey.from_string(context.type)
        schema = stores[key.store].get((key.schema, key.version))
        return jsonschema_colander.types.Object.from_json(schema)()

    def get_initial_data(self, request, *, context=None):
        return context.content

    @trigger(name='save', title='Update document')
    def save(self, request, data, *, context):
        form = self.get_form(request, context=context)
        appstruct = form.validate(data)
        context.content = appstruct
        return Response.redirect(
            request.url_for(context, 'view'))


@registry.register(
    Document, '/', name="view",
    requirements={"type": matchers.Wildcard('schema2.1.2*')})
@html
@renderer
def schema2_document_index(request, *, context: Document):
    return f"I use a schema2: {escape(context.type)}"


@registry.register(
    Document, '/', name="view",
    requirements={"type": equal_to('schema1.1.0@reha')})
@html
@renderer
def schema1_document_index(request, context: Document):
    return f"I use a schema1: {escape(context.type)}"
