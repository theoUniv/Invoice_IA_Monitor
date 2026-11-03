"""Rendu PDF d'un document selon son gabarit, avec relevé des boîtes englobantes des valeurs.

Les boîtes (en mm, origine en haut à gauche, page A4) sont la vérité terrain de position :
elles servent à étiqueter les mots OCR pour les modèles « mise en page » (LayoutLMv3, LiLT).
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import matplotlib
from fpdf import FPDF

from gedbench.corpus.templates import Template

_FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
_FONT_FILES = {
    "sans": ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
    "serif": ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf"),
    "mono": ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf"),
}
_FIXED_DATE = datetime(2026, 1, 1, tzinfo=UTC)
PAGE_W, PAGE_H, MARGIN = 210.0, 297.0, 15.0


class _Doc(FPDF):
    def __init__(self, tpl: Template):
        super().__init__(unit="mm", format="A4")
        self.tpl = tpl
        regular, bold = _FONT_FILES[tpl.font]
        self.add_font(tpl.font, "", str(_FONT_DIR / regular))
        self.add_font(tpl.font, "B", str(_FONT_DIR / bold))
        self.set_auto_page_break(False)
        self.set_margins(MARGIN, MARGIN, MARGIN)
        self.set_creator("gedbench")
        self.set_creation_date(_FIXED_DATE)  # rendu déterministe : horodatage fixe
        self.boxes: dict[str, list[float]] = {}

    def font(self, size_delta: float = 0, bold: bool = False) -> float:
        size = self.tpl.base_size + size_delta
        self.set_font(self.tpl.font, "B" if bold else "", size)
        return size * 0.3528 * 1.45  # hauteur de ligne en mm

    def text_at(
        self,
        x: float,
        y: float,
        text: str,
        field: str | None = None,
        align: str = "L",
        width: float | None = None,
        bold: bool = False,
        size_delta: float = 0,
    ) -> float:
        """Écrit `text` en (x, y) ; renvoie la hauteur de ligne. Enregistre la boîte si `field`."""
        h = self.font(size_delta, bold)
        w = width if width is not None else self.get_string_width(text) + 0.5
        self.set_xy(x, y)
        self.cell(w, h, text, align=align)
        if field:
            tw = self.get_string_width(text)
            x0 = {"L": x, "C": x + (w - tw) / 2, "R": x + w - tw}[align]
            self.boxes[field] = [round(x0, 2), round(y, 2), round(x0 + tw, 2), round(y + h, 2)]
        return h

    def kv(
        self,
        x: float,
        y: float,
        label: str,
        value: str,
        field: str,
        label_w: float,
        bold_value: bool = False,
        align_value: str = "L",
        value_w: float | None = None,
    ) -> float:
        self.font()
        label_w = max(label_w, self.get_string_width(f"{label} :") + 2)  # jamais de chevauchement
        self.text_at(x, y, f"{label} :", width=label_w)
        return self.text_at(
            x + label_w, y, value, field=field, bold=bold_value, align=align_value, width=value_w
        )


def render_document(doc: dict, tpl: Template, out_path: Path) -> dict[str, list[float]]:
    """Rend `doc` (valeurs déjà formatées) en PDF. Renvoie les boîtes des neuf champs."""
    pdf = _Doc(tpl)
    pdf.add_page()
    L = tpl.label_set
    sup, cli = doc["supplier"], doc["client"]
    r, g, b = tpl.accent
    content_w = PAGE_W - 2 * MARGIN

    # --- Bandeau : bloc émetteur et titre --------------------------------------
    y = MARGIN
    # Le titre occupe toujours la moitié laissée libre par le bloc émetteur (pas de chevauchement) ;
    # son alignement à l'intérieur de cette moitié varie selon le gabarit.
    right_half = tpl.supplier_pos != "top_right"
    sup_x = MARGIN if right_half else PAGE_W / 2 - 10
    title_x, title_w = (
        (PAGE_W / 2 + 15, PAGE_W / 2 - 15 - MARGIN) if right_half else (MARGIN, PAGE_W / 2 - 30)
    )
    # Pseudo-logo : un aplat de couleur, comme les logos que la RAD exploitait (P2 §1.1)
    pdf.set_fill_color(r, g, b)
    pdf.rect(sup_x, y, 12, 12, style="F")
    yy = y
    pdf.set_text_color(r, g, b)
    yy += pdf.text_at(sup_x + 15, yy, sup["name"], field="supplier_name", bold=True, size_delta=3)
    pdf.set_text_color(0, 0, 0)
    yy += pdf.text_at(sup_x + 15, yy, sup["street"])
    yy += pdf.text_at(sup_x + 15, yy, f"{sup['postcode']} {sup['city']}")
    if tpl.supplier_pos != "footer":
        yy += pdf.kv(sup_x + 15, yy, L["siret"], sup["siret"], "supplier_siret", 22)
        yy += pdf.kv(sup_x + 15, yy, L["vat"], sup["vat"], "supplier_vat", 38)

    title = "DEVIS" if doc["doc_type"] == "devis" else "FACTURE"
    pdf.set_text_color(r, g, b)
    pdf.text_at(title_x, y, title, bold=True, size_delta=9, align=tpl.title_align, width=title_w)
    pdf.set_text_color(0, 0, 0)
    y = max(yy, y + 18) + 6

    # --- Numéro et date ------------------------------------------------------------
    if tpl.meta_style == "kv_lines":
        y += pdf.kv(MARGIN, y, L["number"], doc["invoice_number"], "invoice_number", 38, bold_value=True)
        y += pdf.kv(MARGIN, y, L["date"], doc["issue_date"], "issue_date", 38)
    elif tpl.meta_style == "meta_table":
        h = pdf.font()
        pdf.set_draw_color(r, g, b)
        pdf.rect(MARGIN, y, 90, 2 * h + 2)
        pdf.line(MARGIN + 42, y, MARGIN + 42, y + 2 * h + 2)
        pdf.kv(MARGIN + 1, y + 1, L["number"], doc["invoice_number"], "invoice_number", 41, bold_value=True)
        pdf.kv(MARGIN + 1, y + 1 + h, L["date"], doc["issue_date"], "issue_date", 41)
        y += 2 * h + 2
    else:  # inline : « Facture n° X du DATE »
        prefix = f"{L['number']} "
        x = MARGIN
        pdf.font()
        pdf.text_at(x, y, prefix)
        x += pdf.get_string_width(prefix) + 0.5
        pdf.text_at(x, y, doc["invoice_number"], field="invoice_number", bold=True)
        x += pdf.get_string_width(doc["invoice_number"]) + 2
        pdf.font()
        pdf.text_at(x, y, "du")
        x += pdf.get_string_width("du ") + 0.5
        y += pdf.text_at(x, y, doc["issue_date"], field="issue_date")
    y += 6

    # --- Bloc client -----------------------------------------------------------------
    cx = PAGE_W / 2 + 5 if tpl.supplier_pos != "top_right" else MARGIN
    pdf.text_at(cx, y, L["client"], bold=True)
    cy = y + pdf.font()
    cy += pdf.text_at(cx, cy, cli["name"], field="client_name")
    cy += pdf.text_at(cx, cy, cli["street"])
    cy += pdf.text_at(cx, cy, f"{cli['postcode']} {cli['city']}")
    y = cy + 8

    # --- Tableau des lignes -----------------------------------------------------------
    cols = [
        ("Désignation", 82, "L"),
        ("Qté", 14, "R"),
        ("PU HT", 28, "R"),
        ("TVA", 14, "R"),
        ("Total HT", 42, "R"),
    ]
    h = pdf.font() + 1
    pdf.set_fill_color(r, g, b)
    pdf.set_text_color(255, 255, 255)
    x = MARGIN
    for name, w, al in cols:
        pdf.set_xy(x, y)
        pdf.font(bold=True)
        pdf.cell(w, h, name, border=1 if tpl.table_style == "grid" else 0, align=al, fill=True)
        x += w
    pdf.set_text_color(0, 0, 0)
    y += h
    for i, item in enumerate(doc["items"]):
        x = MARGIN
        fill = tpl.table_style == "zebra" and i % 2 == 0
        pdf.set_fill_color(235, 235, 235)
        values = [
            item["description"],
            str(item["quantity"]),
            item["unit_price"],
            item["vat_rate"],
            item["total"],
        ]
        for (_, w, al), v in zip(cols, values, strict=True):
            pdf.set_xy(x, y)
            pdf.font()
            pdf.cell(w, h, v, border=1 if tpl.table_style == "grid" else 0, align=al, fill=fill)
            x += w
        y += h
        if tpl.table_style == "plain":
            pdf.set_draw_color(200, 200, 200)
            pdf.line(MARGIN, y, MARGIN + sum(c[1] for c in cols), y)
    y += 6

    # --- Totaux ---------------------------------------------------------------------------
    totals = [
        (L["ht"], doc["total_ht"], "total_ht"),
        (L["tva"], doc["total_tva"], "total_tva"),
        (L["ttc"], doc["total_ttc"], "total_ttc"),
    ]
    if tpl.totals_style == "full_width":
        x = MARGIN
        pdf.set_draw_color(r, g, b)
        pdf.line(MARGIN, y, PAGE_W - MARGIN, y)
        y += 2
        third = content_w / 3
        for label, value, field in totals:
            pdf.text_at(x, y, label, width=third, align="C")
            pdf.text_at(
                x,
                y + pdf.font() + 1,
                value,
                field=field,
                width=third,
                align="C",
                bold=field == "total_ttc",
                size_delta=1,
            )
            x += third
        y += 2 * pdf.font() + 6
    else:
        bx, bw = PAGE_W - MARGIN - 85, 85
        h = pdf.font() + 1
        if tpl.totals_style == "box_right":
            pdf.set_draw_color(r, g, b)
            pdf.rect(bx, y - 1, bw, 3 * h + 2)
        for label, value, field in totals:
            pdf.kv(
                bx + 2,
                y,
                label,
                value,
                field,
                40,
                bold_value=field == "total_ttc",
                align_value="R",
                value_w=bw - 44,
            )
            y += h
        y += 8

    # --- Pied de page : mentions légales ----------------------------------------------------
    fy = PAGE_H - MARGIN - 18
    pdf.set_draw_color(180, 180, 180)
    pdf.line(MARGIN, fy - 2, PAGE_W - MARGIN, fy - 2)
    pdf.text_at(
        MARGIN, fy, f"{sup['name']} — {sup['street']}, {sup['postcode']} {sup['city']}", size_delta=-2
    )
    fy += pdf.font(-2)
    if tpl.supplier_pos == "footer":
        x = MARGIN
        pdf.text_at(x, fy, f"{L['siret']} :", size_delta=-2)
        x += pdf.get_string_width(f"{L['siret']} :") + 1.5
        pdf.text_at(x, fy, sup["siret"], field="supplier_siret", size_delta=-2)
        x += pdf.get_string_width(sup["siret"]) + 4
        pdf.text_at(x, fy, f"{L['vat']} :", size_delta=-2)
        x += pdf.get_string_width(f"{L['vat']} :") + 1.5
        pdf.text_at(x, fy, sup["vat"], field="supplier_vat", size_delta=-2)
        fy += pdf.font(-2)
    pdf.text_at(MARGIN, fy, doc["payment_terms"], size_delta=-2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
    return pdf.boxes
