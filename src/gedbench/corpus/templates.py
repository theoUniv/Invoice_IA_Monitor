"""Douze gabarits de mise en page et de conventions d'écriture.

Un gabarit fixe à la fois la géométrie (position des blocs, style du tableau, encadré des
totaux) et les conventions (libellés, format de date, de montant, de numéro, d'identifiants).
C'est la « définition de facture » de ReadSoft (P2 §1.1.2) : une chaîne à gabarits doit être
paramétrée pour chacun d'eux, un modèle appris doit les généraliser.

Les dimensions varient de façon croisée (pas de pas commun), de sorte que deux gabarits
diffèrent sur plusieurs dimensions à la fois.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date

FONTS = ["sans", "serif", "mono"]
TITLE_ALIGN = ["L", "C", "R"]
SUPPLIER_POS = ["top_left", "top_right", "footer"]
META_STYLE = ["kv_lines", "meta_table", "inline"]
TABLE_STYLE = ["grid", "zebra", "plain"]
TOTALS_STYLE = ["box_right", "lines_right", "full_width"]
DATE_FORMAT = ["dmy_slash", "long", "iso", "dmy_dot"]
AMOUNT_FORMAT = ["fr_space_euro", "fr_dot_eur", "plain_euro", "fr_space"]
NUMBER_PATTERN = ["FAC-{y}-{n:05d}", "F{y}{m:02d}-{n:04d}", "{y}/{n:06d}", "INV{n:07d}", "FA{n:06d}"]
ID_STYLE = ["grouped", "compact"]

LABELS = [
    {
        "number": "N° de facture",
        "date": "Date",
        "ht": "Total HT",
        "tva": "TVA",
        "ttc": "Total TTC",
        "siret": "SIRET",
        "vat": "N° TVA intracom.",
        "client": "Facturé à",
    },
    {
        "number": "Facture n°",
        "date": "Date d'émission",
        "ht": "Montant HT",
        "tva": "Montant TVA",
        "ttc": "Net à payer",
        "siret": "N° SIRET",
        "vat": "TVA intracommunautaire",
        "client": "Client",
    },
    {
        "number": "Référence",
        "date": "Émise le",
        "ht": "Base HT",
        "tva": "Total TVA",
        "ttc": "Montant TTC",
        "siret": "Siret",
        "vat": "N° TVA",
        "client": "Destinataire",
    },
    {
        "number": "Numéro",
        "date": "Date de facture",
        "ht": "Sous-total HT",
        "tva": "TVA due",
        "ttc": "TOTAL TTC",
        "siret": "SIRET",
        "vat": "Identifiant TVA",
        "client": "Adressé à",
    },
]

_MONTHS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]


@dataclass(frozen=True)
class Template:
    template_id: int
    font: str
    base_size: float
    title_align: str
    supplier_pos: str
    meta_style: str
    table_style: str
    totals_style: str
    date_format: str
    amount_format: str
    number_pattern: str
    id_style: str
    labels: int
    accent: tuple[int, int, int]

    def as_dict(self) -> dict:
        return asdict(self)

    # ---- conventions d'écriture -------------------------------------------------
    def fmt_date(self, d: date) -> str:
        return {
            "dmy_slash": d.strftime("%d/%m/%Y"),
            "long": f"{d.day}{'er' if d.day == 1 else ''} {_MONTHS[d.month - 1]} {d.year}",
            "iso": d.isoformat(),
            "dmy_dot": d.strftime("%d.%m.%Y"),
        }[self.date_format]

    def fmt_amount(self, cents: int) -> str:
        neg = cents < 0
        cents = abs(cents)
        units, dec = divmod(cents, 100)
        if self.amount_format == "plain_euro":
            s = f"{units}.{dec:02d} €"
        else:
            sep = "." if self.amount_format == "fr_dot_eur" else " "
            grouped = f"{units:,}".replace(",", sep)
            s = f"{grouped},{dec:02d}"
            s += {"fr_space_euro": " €", "fr_dot_eur": " EUR", "fr_space": ""}[self.amount_format]
        return f"-{s}" if neg else s

    def fmt_number(self, d: date, seq: int, is_quote: bool) -> str:
        num = self.number_pattern.format(y=d.year, m=d.month, n=seq)
        if is_quote:
            num = "D" + num.lstrip("FACINV-")
        return num

    def fmt_siret(self, siret: str) -> str:
        if self.id_style == "grouped":
            return f"{siret[:3]} {siret[3:6]} {siret[6:9]} {siret[9:]}"
        return siret

    def fmt_vat(self, vat: str) -> str:
        if self.id_style == "grouped":
            return f"{vat[:4]} {vat[4:7]} {vat[7:10]} {vat[10:]}"
        return vat

    @property
    def label_set(self) -> dict[str, str]:
        return LABELS[self.labels]


_ACCENTS = [(31, 78, 121), (120, 40, 40), (40, 100, 60), (60, 60, 60), (110, 70, 20), (70, 50, 120)]


def build_templates(n: int = 12) -> list[Template]:
    templates = []
    for t in range(n):
        templates.append(
            Template(
                template_id=t,
                font=FONTS[t % 3],
                base_size=[9.0, 10.0, 11.0, 9.5][t % 4],
                title_align=TITLE_ALIGN[(t // 3) % 3],
                supplier_pos=SUPPLIER_POS[(t + t // 4) % 3],
                meta_style=META_STYLE[(t // 2) % 3],
                table_style=TABLE_STYLE[(t + 1) % 3],
                totals_style=TOTALS_STYLE[(t // 4 + t) % 3],
                date_format=DATE_FORMAT[(t * 3 + 1) % 4],
                amount_format=AMOUNT_FORMAT[(t + t // 2) % 4],
                number_pattern=NUMBER_PATTERN[t % 5],
                id_style=ID_STYLE[(t // 2) % 2],
                labels=(t * 5 + 2) % 4,
                accent=_ACCENTS[t % len(_ACCENTS)],
            )
        )
    return templates
