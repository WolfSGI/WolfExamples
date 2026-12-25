from typing import Any, NamedTuple
from prejudice.errors import ConstraintError
from wolf.app.request import Request
from authsources.identity import User
from signature_registries import TypedRegistry
from permissions import allowed
from .folder import edit_folder
from .models import Folder


class Actions(TypedRegistry):

    class Types(NamedTuple):
        request: type[Request] = Request
        view: type = Any
        context: type = Any


actions = Actions()


def is_not_anonymous(request, view, context):
    if request.get(User) is None:
        raise ConstraintError('User is anonymous.')


def is_anonymous(request, view, context):
    if request.get(User) is not None:
        raise ConstraintError('User is not anonymous.')


@actions.register(
    {"context": Folder}, name='add_document', title='Add new document',
    conditions=(allowed(edit_folder),))
def add_document_action(request, view, context):
    return request.url_for('document_create', folder_id=context.id)


@actions.register(
    ..., name='login', title='Login', description='Login action',
    conditions=(is_anonymous,))
def login_action(request, view, item):
    return request.application_uri + '/login'


@actions.register(
    ..., name='register', title='Register', description='Registration',
    conditions=(is_anonymous,))
def register_action(request, view, item):
    return request.application_uri + '/register'


@actions.register(
    ..., name='logout', title='Logout', description='Logout action',
    conditions=(is_not_anonymous,))
def logout_action(request, view, item):
    return request.application_uri + '/logout'
