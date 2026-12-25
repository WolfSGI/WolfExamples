import os
import subprocess
import sys
import time
import pytest
from pathlib import Path
from fakeredis import FakeRedis
from redis import Redis
from rq import Queue, SimpleWorker
from webtest import TestApp


@pytest.fixture
def app(examples, monkeypatch):
    # Nothing listens there, even if you have a Redis running.
    monkeypatch.setenv("RQ_REDIS_URL", "redis://localhost:1")
    return examples("jobs")


@pytest.fixture
def client(app):
    return TestApp(app)


@pytest.fixture
def queue(app, monkeypatch):
    """The queue of the application, with a Redis in memory."""
    from jobs import tasks

    monkeypatch.setattr(tasks.time, "sleep", lambda duration: None)
    queue = Queue(connection=FakeRedis())
    app.services.register_value(Queue, queue)
    return queue


def start(client):
    return client.get("/").form.submit(status=303)


def work(queue):
    SimpleWorker([queue], connection=queue.connection).work(burst=True)


def test_without_redis(client):
    # The application starts, only the queue is missing.
    client.get("/", status=200)
    client.post("/jobs", status=503).mustcontain(
        "The job queue is unavailable", "jobs/README.rst")
    client.get("/jobs/some-job", status=503)


def test_queue_configuration(app):
    from jobs.queue import JobQueue

    queue = JobQueue("redis://example.com:1234", name="slow").queue
    options = queue.connection.connection_pool.connection_kwargs
    assert type(queue.connection) is Redis
    assert (options["host"], options["port"]) == ("example.com", 1234)
    assert queue.name == "slow"


def test_job(client, queue):
    response = start(client)
    job, = queue.jobs
    assert response.location == f"http://localhost/jobs/{job.id}"

    page = response.follow()
    page.mustcontain("queued", "Check that a worker is running.")
    # The page follows the job.
    assert page.html.find("meta", {"http-equiv": "refresh"})

    work(queue)
    page = client.get(response.location)
    page.mustcontain("finished", f"Result: {job.return_value()}")
    assert not page.html.find("meta", {"http-equiv": "refresh"})


def test_failed_job(client, queue, monkeypatch):
    from jobs import tasks

    def fail(*args):
        raise RuntimeError("A mistake.")

    response = start(client)
    monkeypatch.setattr(tasks.random, "randint", fail)
    work(queue)
    page = client.get(response.location)
    page.mustcontain("failed", no=("A mistake.", "Result:"))


@pytest.mark.parametrize("job_id", ("unknown", "not:valid"))
def test_unknown_job(client, queue, job_id):
    client.get(f"/jobs/{job_id}", status=404).mustcontain(
        "This job is unknown, or expired.")


def test_start_needs_a_post(client, queue):
    client.get("/jobs", status=405)
    assert queue.jobs == []


def test_roll_dice(queue):
    from jobs.tasks import roll_dice

    dice = roll_dice(5)
    assert len(dice) == 5
    assert set(dice) <= {1, 2, 3, 4, 5, 6}


@pytest.mark.skipif(
    "TEST_REDIS_URL" not in os.environ,
    reason="TEST_REDIS_URL is not set: no Redis to use."
)
def test_real_worker(examples, tmp_path, monkeypatch):
    """The commands of the README: a Redis, and a worker in its own process."""
    # Read by the application, and by the worker.
    monkeypatch.setenv("RQ_REDIS_URL", os.environ["TEST_REDIS_URL"])
    client = TestApp(examples("jobs"))
    url = start(client).location
    client.get(url).mustcontain("queued")

    rq = Path(sys.executable).with_name("rq")
    worker = subprocess.Popen(
        [rq, "worker", "--burst"], cwd=tmp_path / "examples")
    try:
        seen = set()
        deadline = time.monotonic() + 30
        while (page := client.get(url)).html.find("meta"):
            assert worker.poll() in (None, 0), "The worker crashed."
            assert time.monotonic() < deadline, page.text
            seen.add(page.html.find("strong").text)
            time.sleep(0.2)
        assert "started" in seen
        page.mustcontain("finished", "Result: [")
        assert worker.wait(timeout=10) == 0
    finally:
        worker.kill()
        worker.wait()
