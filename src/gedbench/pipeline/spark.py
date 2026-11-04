"""Session Spark locale configurée pour le banc d'essai.

Le même code s'exécute sur un cluster : seule l'URL du maître change (`GEDBENCH_SPARK_MASTER`).
"""

from __future__ import annotations

import os
import sys


def get_spark(app: str = "gedbench", cores: int | None = None):
    from pyspark.sql import SparkSession

    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
    master = os.environ.get("GEDBENCH_SPARK_MASTER", f"local[{cores or '*'}]")
    return (
        SparkSession.builder.appName(app)
        .master(master)
        .config("spark.driver.memory", os.environ.get("GEDBENCH_SPARK_DRIVER_MEMORY", "4g"))
        # Un portable peut se suspendre : l'exécuteur local ne doit pas être déclaré perdu à la reprise
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.executor.heartbeatInterval", "120s")
        .config("spark.network.timeout", "86400s")
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .config("spark.sql.execution.arrow.maxRecordsPerBatch", "8")
        .config("spark.python.worker.reuse", "true")  # garde les modèles chargés entre les tâches
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.sql.shuffle.partitions", str(max(8, (cores or os.cpu_count() or 8) * 2)))
        .getOrCreate()
    )
