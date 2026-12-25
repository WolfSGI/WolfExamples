from redis import Redis
from redis.exceptions import ConnectionError, TimeoutError
from rq import Queue
from kettu.exceptions import HTTPError
from wolf.app.pluggability import Installable


class JobQueue(Installable):
    """Gives a rq `Queue` to the views that ask for it."""

    def __init__(self, url: str, name: str = "default"):
        # Nothing is sent to Redis until the queue is used.
        connection = Redis.from_url(url, socket_connect_timeout=2)
        self.queue = Queue(name, connection=connection)

    def install(self, application):
        application.services.register_value(Queue, self.queue)


def queue_unavailable(handler):
    """Middleware: Redis can be down, this is not a bug of the application."""
    def check_queue(request):
        try:
            return handler(request)
        except (ConnectionError, TimeoutError) as exc:
            raise HTTPError(
                503,
                "The job queue is unavailable: Redis does not answer.\n"
                "See jobs/README.rst to start it."
            ) from exc
    return check_queue
