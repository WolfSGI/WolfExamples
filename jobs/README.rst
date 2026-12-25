Background jobs
###############

A view puts a task in a queue and answers at once. A worker, which is another
process, executes the task. The queue is in Redis, and uses `rq`.

- `queue.py`: the service that gives the queue to the views
- `tasks.py`: what the worker executes
- `views.py`: start a job, then follow it

Run Redis and a worker, each in its own terminal, from the root of the
repository:

.. code-block:: bash

  docker run --rm -p 127.0.0.1:6379:6379 redis
  rq worker

Then start the application:

.. code-block:: bash

  python example.py jobs

The application starts without Redis: it answers with a 503 when the queue is
needed. If Redis is elsewhere, set `RQ_REDIS_URL` for the application and for
the worker.
