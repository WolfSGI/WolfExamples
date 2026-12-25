from typing import Any
from collections import deque
from wolf.resolvers import Located
from wolf.rendering import renderer
from wolf.app.request import Request
from wolf.app.services.flash import SessionMessages
from wolf.rendering.ui import SlotRegistry, LayoutRegistry, SubSlotRegistry
from .actions import Actions


slots = SlotRegistry()
layouts = LayoutRegistry()
subslots = SubSlotRegistry()


@layouts.register(..., name="")
@renderer(template='layout', layout_name=None)
def default_layout(
        request: Request, view: Any, context: Any, name: str, content: str):
    return {'content': content}


@slots.register(..., name='actions')
@renderer(template='slots/actions', layout_name=None)
def actions(request: Request, view: Any, context: Any, *, items):
    found = request.get(Actions).match_grouped(request, view, context)
    return {
        'actions': [
            (action.__metadata__, action(request, view, context))
            for action in found.values()
            if not action.__evaluate__(request, view, context)
        ]
    }


@slots.register(..., name='above_content')
class AboveContent:

    @renderer(template='slots/above', layout_name=None)
    def __call__(
            self, request: Request, view: Any, context: Any, *, items):
        return {
            'items': [
                item(request, manager=self, view=view, context=context)
                for item in items
            ]
        }


@subslots.register({"manager": AboveContent}, name='messages')
@renderer(template='slots/messages', layout_name=None)
def messages(
        request: Request, manager: AboveContent, view: Any, context: Any):
    flash = request.get(SessionMessages)
    return {
        'messages': list(flash)
    }


@subslots.register({'manager': AboveContent}, name='crumbs')
@renderer(template='slots/breadcrumbs', layout_name=None)
def breadcrumbs(
        request: Request, manager: AboveContent, view: Any, context: Any):
    node = context
    parents = deque()
    while node is not None:
        if type(node) is Located:
            parents.appendleft((node.__path__, node))
            node = node.__parent__
        else:
            node = None

    return {
        'crumbs': parents
    }
