"""Ajoute au rapport 07 la section « chaîne figée face à 500 factures neuves »."""

import sys

from gedbench import logs
from gedbench.config import load_config
from gedbench.evaluation.fresh_check import fresh_section

logs.configure("--json-logs" in sys.argv)
cfg = load_config(None)
sec = fresh_section(cfg)
path = cfg.path("reports") / "07_protocole.md"
text = path.read_text()
marker = "\n## 3. Chaîne figée"
if marker in text:
    text = text[: text.index(marker)]
path.write_text(text.rstrip("\n") + "\n" + sec)
print(sec)
