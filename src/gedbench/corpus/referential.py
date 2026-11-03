"""Référentiels d'entreprises (fournisseurs et clients) avec identifiants valides.

Chaque fournisseur est rattaché à un gabarit unique : c'est l'hypothèse de travail de
CloudScan (P2 §1.2.3), « un émetteur = un gabarit », qui rend possible le découpage
par gabarit jamais vu.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass

from faker import Faker

from gedbench.validation.rules import luhn_complete, vat_from_siren

LEGAL_FORMS = ["SAS", "SARL", "SA", "EURL", "SASU", "SCOP"]


@dataclass(frozen=True)
class Company:
    company_id: str
    name: str
    siren: str
    siret: str
    vat: str
    street: str
    postcode: str
    city: str
    template_id: int | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def _siren(rng: random.Random) -> str:
    return luhn_complete(f"{rng.randint(1, 99_999_999):08d}")


def _company(fake: Faker, rng: random.Random, prefix: str, i: int, used_names: set[str]) -> Company:
    while True:
        base = fake.last_name() if rng.random() < 0.5 else fake.company().split(" ")[0].strip(",")
        suffix = rng.choice(["", " & Fils", " Conseil", " Services", " Industrie", " Distribution", " Group"])
        name = f"{base}{suffix} {rng.choice(LEGAL_FORMS)}"
        if name not in used_names:
            used_names.add(name)
            break
    siren = _siren(rng)
    siret = luhn_complete(siren + f"{rng.randint(1, 99):04d}")
    return Company(
        company_id=f"{prefix}{i:04d}",
        name=name,
        siren=siren,
        siret=siret,
        vat=vat_from_siren(siren),
        street=fake.street_address(),
        postcode=fake.postcode(),
        city=fake.city(),
    )


def build_referential(n_suppliers: int, n_clients: int, n_templates: int, seed: int):
    fake = Faker("fr_FR")
    fake.seed_instance(seed)
    rng = random.Random(seed)
    used: set[str] = set()
    suppliers = []
    for i in range(n_suppliers):
        c = _company(fake, rng, "S", i, used)
        # Répartition équilibrée des émetteurs entre gabarits
        suppliers.append(Company(**{**c.as_dict(), "template_id": i % n_templates}))
    clients = [_company(fake, rng, "C", i, used) for i in range(n_clients)]
    return suppliers, clients
