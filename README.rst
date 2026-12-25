Examples for Wolf (WSGI Framework)
##################################

.. code-block:: bash

  python -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
  python example.py routing
  python example.py zodb
  python example.py traject
  python example.py graphql
  python example.py jobs


You can now access your application on http://localhost:8000

`routing` and `traject` show how to give permissions to the users: the same rule
protects a view and hides its link. See `permissions.py`, which they share. In
`traject`, log in as `ana` to edit the documents of the first type, or as `bob`
for those of the second one: their password is their name.

The `jobs` example also needs Redis and a worker: see `jobs/README.rst`.


Tests
#####

Each example has its own tests, which also start it as `example.py` does. They
work on a copy: your databases and sessions are not altered.

.. code-block:: bash

  pip install -r requirements-test.txt
  pytest tests                  # every example
  pytest tests/test_routing.py  # a single one

Redis is not needed: the tests of `jobs` replace it with `fakeredis`.

A last test uses a real Redis and a real worker, as the CI does. It is skipped
unless you give it a Redis. The worker executes everything it finds in the
`default` queue: use an empty Redis.

.. code-block:: bash

  docker run --rm -p 127.0.0.1:6379:6379 redis
  TEST_REDIS_URL=redis://localhost:6379 pytest tests/test_jobs.py
