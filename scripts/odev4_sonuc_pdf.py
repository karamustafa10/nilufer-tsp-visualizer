"""Ödev 4 sonuç PDF'i üretir."""

from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from algorithms.aco_shortest_path import ShortestPathGraph, ant_colony_shortest_path

OUT = ROOT / "odev4_sonuc.pdf"


def _register_fonts() -> tuple[str, str]:
    candidates = [
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for regular, bold in candidates:
        if Path(regular).exists() and Path(bold).exists():
            pdfmetrics.registerFont(TTFont("AppSans", regular))
            pdfmetrics.registerFont(TTFont("AppSans-Bold", bold))
            return "AppSans", "AppSans-Bold"
    return "Helvetica", "Helvetica-Bold"


def build_pdf(seed: int = 42) -> Path:
    font, font_bold = _register_fonts()
    graph = ShortestPathGraph()
    params = dict(
        start="A",
        goal="E",
        n_ants=3,
        n_iterations=5,
        alpha=1.0,
        beta=2.0,
        rho=0.5,
        tau0=1.0,
        q=1.0,
        seed=seed,
    )
    best_path, best_cost, logs = ant_colony_shortest_path(graph=graph, **params)

    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "TitleTR",
        parent=styles["Title"],
        fontName=font_bold,
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        spaceAfter=8,
    )
    h2 = ParagraphStyle(
        "H2TR",
        parent=styles["Heading2"],
        fontName=font_bold,
        fontSize=13,
        leading=16,
        spaceBefore=12,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "BodyTR",
        parent=styles["Normal"],
        fontName=font,
        fontSize=10.5,
        leading=14,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    small = ParagraphStyle(
        "SmallTR",
        parent=body,
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#444444"),
    )

    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="Ödev 4 – ACO En Kısa Yol Sonuçları",
    )
    story = []

    story.append(Paragraph("Ödev 4 – Karınca Koloni Algoritması ile En Kısa Yol", title))
    story.append(Paragraph("A düğümünden E düğümüne en kısa yol bulma sonuç raporu", body))
    story.append(Spacer(1, 6))

    story.append(Paragraph("1. Graf Bilgileri", h2))
    edge_rows = [["Başlangıç", "Bitiş", "Mesafe"]]
    for u, v, w in graph.edges:
        edge_rows.append([u, v, f"{w:g}"])
    edge_table = Table(edge_rows, colWidths=[4 * cm, 4 * cm, 4 * cm])
    edge_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), font_bold),
                ("FONTNAME", (0, 1), (-1, -1), font),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1c2a23")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#888888")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6f4")]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(edge_table)

    story.append(Paragraph("2. ACO Parametreleri", h2))
    story.append(
        Paragraph(
            "τ<sub>0</sub> = 1, α = 1, β = 2, ρ = 0.5, karınca sayısı = 3, "
            "maksimum iterasyon = 5, Q = 1, sezgisel bilgi η<sub>ij</sub> = 1 / d<sub>ij</sub>, "
            f"seed = {seed}",
            body,
        )
    )

    story.append(Paragraph("3. İterasyon Sonuçları", h2))
    for log in logs:
        story.append(Paragraph(f"<b>İterasyon {log.iteration}</b>", body))
        rows = [["Karınca", "Yol", "Maliyet"]]
        for ant in log.ants:
            path = graph.format_path(ant.path)
            if ant.path[-1] != "E":
                rows.append([f"{ant.ant_id}", f"{path} (çıkmaz)", "—"])
            else:
                rows.append([f"{ant.ant_id}", path, f"{ant.cost:.0f}"])
        rows.append(
            [
                "En iyi",
                graph.format_path(log.best_path),
                f"{log.best_cost:.0f}",
            ]
        )
        t = Table(rows, colWidths=[2.2 * cm, 11 * cm, 2.5 * cm])
        t.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, 0), font_bold),
                    ("FONTNAME", (0, 1), (-1, -2), font),
                    ("FONTNAME", (0, -1), (-1, -1), font_bold),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2a3b32")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e8f5e9")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#9aafa3")),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                    ("ALIGN", (2, 0), (2, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(t)
        story.append(Spacer(1, 6))

    story.append(Paragraph("4. Sonuç", h2))
    result_rows = [
        ["En kısa yol", graph.format_path(best_path)],
        ["Toplam maliyet", f"{best_cost:.0f}"],
        ["İterasyon sayısı", "5"],
    ]
    result = Table(result_rows, colWidths=[5 * cm, 10.5 * cm])
    result.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), font_bold),
                ("FONTNAME", (1, 0), (1, -1), font),
                ("FONTSIZE", (0, 0), (-1, -1), 11),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff8e7")),
                ("BOX", (0, 0), (-1, -1), 1.2, colors.HexColor("#d4a24c")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d4a24c")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(result)
    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "Not: Aynı maliyetli alternatif optimum yol: A → B → C → D → E (maliyet 8). "
            "PDF, seed=42 ile üretilen ACO koşusunun çıktısını yansıtır.",
            small,
        )
    )
    story.append(
        Paragraph(
            "Kod: algorithms/aco_shortest_path.py · Demo: web/odev4.html",
            small,
        )
    )

    doc.build(story)
    return OUT


if __name__ == "__main__":
    path = build_pdf()
    print(f"Yazildi: {path}")
