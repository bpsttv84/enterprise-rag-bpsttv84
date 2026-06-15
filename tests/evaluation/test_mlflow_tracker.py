from src.evaluation.mlflow_tracker import MLflowTracker


class _FakeRun:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeMlflow:
    def __init__(self):
        self.params, self.metrics, self.tags = {}, {}, {}
        self.started = None

    def set_tracking_uri(self, uri):
        pass

    def start_run(self, run_name=None):
        self.started = run_name
        return _FakeRun()

    def log_params(self, p):
        self.params.update(p)

    def log_metrics(self, m):
        self.metrics.update(m)

    def set_tags(self, t):
        self.tags.update(t)


def test_log_run_records():
    fake = FakeMlflow()
    tracker = MLflowTracker("uri", enabled=True, mlflow_module=fake)
    tracker.log_run("run1", {"strategy": "recursive"}, {"judge_score": 8.0}, {"emb": "te004"})
    assert fake.started == "run1"
    assert fake.params["strategy"] == "recursive"
    assert fake.metrics["judge_score"] == 8.0
    assert fake.tags["emb"] == "te004"


def test_disabled_skips():
    fake = FakeMlflow()
    tracker = MLflowTracker("uri", enabled=False, mlflow_module=fake)
    tracker.log_run("run1", {}, {})
    assert fake.started is None  # ничего не логировали
