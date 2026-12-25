from typing import Any, NamedTuple
from authsources.identity import User
from prejudice.errors import ConstraintError
from signature_registries import TypedRegistry
from wolf.app.request import Request
from permissions import allowed
from .models import Document
from .views import edit_document


class Actions(TypedRegistry):

    class Types(NamedTuple):
        request: type[Request] = Request
        view: type = Any
        context: type = Any


actions = Actions()


def is_anonymous(request, view, context):
    if request.get(User) is not None:
        raise ConstraintError('User is not anonymous.')


def is_not_anonymous(request, view, context):
    if request.get(User) is None:
        raise ConstraintError('User is anonymous.')


@actions.register(
    {"context": Document}, name='edit', title='Edit',
    conditions=(allowed(edit_document),))
def edit_action(request, view, context):
    return request.url_for(context, 'edit')


@actions.register(
    ..., name='login', title='Login', conditions=(is_anonymous,))
def login_action(request, view, context):
    return request.application_uri + '/login'


@actions.register(
    ..., name='logout', title='Logout', conditions=(is_not_anonymous,))
def logout_action(request, view, context):
    return request.application_uri + '/logout'
