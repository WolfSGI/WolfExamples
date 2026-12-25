from html import escape
import colander
import deform
from authsources.authenticator import Authenticator
from kettu.exceptions import HTTPError
from wolf.resolvers import Located
from wolf.resolvers.traject import ViewRegistry
from wolf.rendering import html, renderer
from wolf.app.services.flash import SessionMessages
from wolf.app.response import Response
from wolf_form import Form, trigger

from . import models
from .resources import somejs


views = ViewRegistry()


@views.register(models.Folder, '/', name="view")
@html
@renderer(template="views/folder")
def folder_index(request, *, context: object):
    return {
        "folder": context,
        # Located: their URL can be asked for.
        "children": [
            Located(child, parent=context, path=f"/{name}", id=name)
            for name, child in context.items()
        ]
    }


@views.register(models.Document, '/', name="view")
@html(resources=[somejs])
@renderer
def doc_index(request, *, context: object):
    return f"This is document {escape(context.name)}"


@views.register(object, '/fail', name="fail1")
def failure(request, *, context: object):
    raise RuntimeError("I am so failing")


@views.register(object, '/fail2', name="fail2")
def failure2(request, *, context: object):
    raise HTTPError(400)



class LoginSchema(colander.Schema):

    username = colander.SchemaNode(
        colander.String(),
        title="Name"
    )

    password = colander.SchemaNode(
        colander.String(),
        title="password",
        widget=deform.widget.PasswordWidget()
    )


@views.register(models.ApplicationRoot, '/login')
class Login(Form):

    def get_schema(self, request, *, context=None):
        return LoginSchema()

    @trigger(name='login', title='Login')
    def save(self, request, data, *, context):
        form = self.get_form(request, context=context)
        appstruct = form.validate(data)
        authenticator = request.get(Authenticator)
        source_id, user = authenticator.challenge(request, appstruct)

        flash = request.get(SessionMessages)
        if user is not None:
            authenticator.remember(request, source_id, user)
            flash.add('Logged in.', type="success")
            return Response.redirect(request.application_uri)

        # Login failed.
        flash.add('Login failed.', type="danger")
        return form.render()


@views.register(models.ApplicationRoot, '/logout')
def logout(request, *, context: object):
    authenticator = request.get(Authenticator)
    authenticator.forget(request)
    flash = request.get(SessionMessages)
    flash.add('Logged out.', type="warning")
    return Response.redirect(request.application_uri)
