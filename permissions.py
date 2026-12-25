"""Who can do what: used by the `routing` and `traject` examples.

A rule is a function that receives the user and an object, and tells whether
this user is accepted. It knows nothing about the request, and can be tested
on its own::

    def edit_folder(user, folder):
        return user.id == folder.author_id

The same rule protects a view, and hides the link that leads to it::

    @views.register(Folder, "/edit", pipeline=(requires(edit_folder),))
    def edit(request, context):
        ...

    @actions.register(
        {"context": Folder}, name="edit", title="Edit",
        conditions=(allowed(edit_folder),))
    def edit_action(request, view, context):
        ...

Hiding a link protects nothing: the view always needs its own rule.

`requires` gives the rule the context of the view, or None without one. With
`RouteResolver`, a previous step of the pipeline can provide it: see
`with_folder` in `routing/folder.py`. A view can also load an object by
itself, then call `check`.

An anonymous user is always refused, without calling the rule.
"""
from authsources.identity import User
from kettu.exceptions import HTTPError
from prejudice.errors import ConstraintError


def is_allowed(request, rule, context=None) -> bool:
    user = request.get(User, default=None)
    return user is not None and rule(user, context)


def check(request, rule, context=None) -> None:
    """Raise a 401 for an anonymous user, a 403 for one that is refused."""
    if request.get(User, default=None) is None:
        raise HTTPError(401)
    if not is_allowed(request, rule, context):
        raise HTTPError(403)


def requires(rule):
    """Protect a view: this goes in its `pipeline`."""
    def middleware(handler):
        def checker(request, **kwargs):
            check(request, rule, kwargs.get("context"))
            return handler(request, **kwargs)
        return checker
    return middleware


def allowed(rule):
    """Hide an action or a slot: this goes in its `conditions`."""
    def condition(request, view, context, **kwargs):
        if not is_allowed(request, rule, context):
            raise ConstraintError("Not allowed.")
    return condition
