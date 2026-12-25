import pathlib
from rq import Queue
from rq.exceptions import NoSuchJobError
from rq.job import JobStatus
from kettu.exceptions import HTTPError
from wolf.abc.resolvers import Params
from wolf.abc.resolvers.routing import Router
from wolf.app.decorators import ondemand
from wolf.app.render import html, renderer
from wolf.app.request import Request
from wolf.app.response import Response
from wolf.rendering.templates import Templates

from .tasks import roll_dice


router = Router()
HERE = pathlib.Path(__file__).parent.resolve()
TEMPLATES = Templates(HERE / 'templates')


@router.register('/')
@html
@renderer(template=TEMPLATES['views/index'], layout_name=None)
def index(request: Request):
    return {}


@router.register('/jobs', methods=['POST'])
@ondemand
def start(request: Request, queue: Queue):
    job = queue.enqueue(roll_dice, 5)
    path = router.path_for('job', job_id=job.id)
    return Response.redirect(request.application_uri + path)


@router.register('/jobs/{job_id}', name='job')
@html
@renderer(template=TEMPLATES['views/job'], layout_name=None)
@ondemand
def follow(queue: Queue, params: Params):
    try:
        job = queue.job_class.fetch(
            params['job_id'], connection=queue.connection)
    except (NoSuchJobError, ValueError) as exc:
        # rq forgets a result after 500 seconds.
        raise HTTPError(404, "This job is unknown, or expired.") from exc
    status = job.get_status(refresh=False)
    return {
        'job': job,
        'status': status.value,
        'pending': status in (JobStatus.QUEUED, JobStatus.STARTED),
        'result': job.return_value()
    }
