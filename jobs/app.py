import os
import structlog
from wolf.app import Application
from wolf.resolvers.routing import RouteResolver

from .queue import JobQueue, queue_unavailable
from .views import router


logger = structlog.get_logger("example.jobs")

# The worker reads the same variable.
REDIS_URL = os.environ.get("RQ_REDIS_URL", "redis://localhost:6379")

# Application
app = Application(
    resolver=RouteResolver(router=router),
    middlewares=(queue_unavailable,)
)

# Install all the services
app.use(
    JobQueue(REDIS_URL)
)
