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
