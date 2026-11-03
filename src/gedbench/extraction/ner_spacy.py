"""Modèles de langue généralistes (famille 3 de la P2 §1.2.1) appliqués aux raisons sociales.

spaCy `fr_core_news_sm` / `fr_core_news_lg` annoncent un F1 entités de 81,3 / 83,9 sur WikiNER.
On mesure ici ce que vaut ce F1 sur une facture (H2, P2 §1.5.3) : la raison sociale du
fournisseur est la première entité ORG lue (règle d'Invoicer), celle du client la première
entité ORG qui suit un libellé client, ou à défaut la deuxième ORG du document.
Les autres champs ne sont pas extraits : spaCy n'a pas d'étiquette pour eux.
"""

from __future__ import annotations

import re

from gedbench.extraction.base import Extraction, Extractor, Page
from gedbench.extraction.invoicer import _spacy
from gedbench.extraction.rules import CLIENT_LABELS


class SpacyNameExtractor(Extractor):
    def __init__(self, model: str = "fr_core_news_sm"):
        self.model = model
        self.name = f"spacy_{model.rsplit('_', 1)[-1]}"

    def extract(self, page: Page) -> Extraction:
        out = Extraction()
        nlp = _spacy(self.model)
        if nlp is None:
            raise RuntimeError(f"modèle spaCy absent : {self.model}")
        doc = nlp(page.text)
        orgs = [e for e in doc.ents if e.label_ == "ORG"]
        if not orgs:
            return out
        out.set("supplier_name", orgs[0].text, 1.0)
        label = re.search(rf"(?:{CLIENT_LABELS})\b", page.text)
        after = [e for e in orgs if label and e.start_char > label.end()]
        client = after[0] if after else (orgs[1] if len(orgs) > 1 else None)
        if client is not None:
            out.set("client_name", client.text, 1.0)
        return out
