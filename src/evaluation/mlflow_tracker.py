"""MLflow tracking (lazy import). # Lesson 4 — track experiments / compare strategies"""
import structlog

log = structlog.get_logger()


class MLflowTracker:
    """Логирование прогонов в MLflow. mlflow импортируется лениво; для тестов инъектируется."""

    def __init__(self, tracking_uri: str, enabled: bool = True, mlflow_module=None) -> None:
        self._uri = tracking_uri
        self._enabled = enabled
        self._mlflow = mlflow_module

    def _ensure(self):
        if self._mlflow is None:
            import mlflow  # ленивый тяжёлый импорт

            mlflow.set_tracking_uri(self._uri)
            self._mlflow = mlflow
        return self._mlflow

    def log_run(
        self,
        run_name: str,
        params: dict,
        metrics: dict,
        tags: dict | None = None,
    ) -> None:
        if not self._enabled:
            log.info("mlflow_disabled_skip", run=run_name)
            return
        mlflow = self._ensure()
        with mlflow.start_run(run_name=run_name):
            mlflow.log_params(params)
            mlflow.log_metrics(metrics)
            if tags:
                mlflow.set_tags(tags)
