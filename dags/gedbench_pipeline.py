"""DAG Airflow du banc d'essai : bronze → silver → gold → rapports.

Même style que les DAG d'Invoicer (`BashOperator` appelant un point d'entrée en ligne de
commande), pour que l'intégration dans Invoicer se limite à copier ce fichier et l'image.
Chaque tâche est idempotente (écriture en mode « overwrite » de sa partition) : une reprise
après échec ne crée ni doublon ni état partiel.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup

CLI = "cd {{ var.value.get('gedbench_home', '/opt/gedbench') }} && gedbench --json-logs"
CONFIG = "--config {{ params.config }}"
RULE_BASED = "invoicer invoicer_silver rules lad_gabarits spacy_sm spacy_lg"

default_args = {
    "owner": "gedbench",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
    "execution_timeout": timedelta(hours=3),
}

with DAG(
    dag_id="gedbench_pipeline",
    description="Banc d'essai IA pour la GED (Partie 3 du mémoire)",
    start_date=datetime(2026, 11, 1),
    schedule=None,
    catchup=False,
    default_args=default_args,
    params={"config": "configs/default.yaml"},
    tags=["gedbench", "ocr", "benchmark"],
) as dag:
    bronze = BashOperator(task_id="bronze_corpus", bash_command=f"{CLI} corpus {CONFIG}")

    with TaskGroup("silver_ocr") as silver:
        ocr = {
            exp: BashOperator(
                task_id=f"ocr_{exp}",
                bash_command=f"{CLI} ocr {exp} {CONFIG} --runner spark",
                pool="spark",
                pool_slots=1,
            )
            for exp in ("preprocessing", "engines", "production")
        }

    with TaskGroup("gold_extraction") as gold:
        rule_based = BashOperator(
            task_id="regles_et_references",
            bash_command=f"{CLI} extract {RULE_BASED} {CONFIG}",
        )
        learned = [
            BashOperator(
                task_id=f"modele_{m}", bash_command=f"{CLI} extract {m} {CONFIG}", pool="gpu", pool_slots=1
            )
            for m in ("camembert", "lilt")
        ]

    with TaskGroup("rapports") as reports:
        r_ocr = BashOperator(task_id="rapport_ocr", bash_command=f"{CLI} report ocr {CONFIG}")
        r_ext = BashOperator(task_id="rapport_extraction", bash_command=f"{CLI} report extraction {CONFIG}")
        r_cal = BashOperator(task_id="rapport_calibration", bash_command=f"{CLI} report calibration {CONFIG}")
        r_cost = BashOperator(task_id="rapport_couts", bash_command=f"{CLI} report couts {CONFIG}")
        r_ext >> r_cal

    bronze >> silver
    ocr["production"] >> gold
    [ocr["preprocessing"], ocr["engines"]] >> r_ocr
    gold >> [r_ext, r_cost]
