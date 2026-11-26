from io import BytesIO
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from app.models.devis import Devis
from app.models.client import Client


def generer_pdf_devis(devis: Devis, client: Client) -> bytes:
    """Génère un PDF pour un devis et retourne son contenu."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="TitreDevis",
            parent=styles["Title"],
            textColor=colors.HexColor("#0B2E4E"),
            alignment=TA_CENTER,
            fontSize=20,
            spaceAfter=12,
        )
    )

    styles.add(
        ParagraphStyle(
            name="TexteDroite",
            parent=styles["Normal"],
            alignment=TA_RIGHT,
        )
    )

    contenu = []

    # Titre
    contenu.append(Paragraph("DEVIS", styles["TitreDevis"]))
    contenu.append(
        Paragraph(f"<b>Numéro :</b> {devis.numero}", styles["Normal"])
    )
    contenu.append(
        Paragraph(
            f"<b>Date :</b> {devis.date_devis.strftime('%d/%m/%Y')}",
            styles["Normal"],
        )
    )

    if devis.date_validite:
        contenu.append(
            Paragraph(
                f"<b>Valable jusqu'au :</b> "
                f"{devis.date_validite.strftime('%d/%m/%Y')}",
                styles["Normal"],
            )
        )

    contenu.append(Spacer(1, 8 * mm))

    # Client
    contenu.append(Paragraph("CLIENT", styles["Heading2"]))
    contenu.append(
        Paragraph(f"<b>{client.nom}</b>", styles["Normal"])
    )

    if client.adresse:
        contenu.append(Paragraph(client.adresse, styles["Normal"]))

    if client.email:
        contenu.append(Paragraph(client.email, styles["Normal"]))

    if client.telephone:
        contenu.append(Paragraph(client.telephone, styles["Normal"]))

    contenu.append(Spacer(1, 8 * mm))

    # Tableau des lignes
    donnees_tableau = [
        [
            "Désignation",
            "Qté",
            "Unité",
            "Prix unitaire",
            "Total HT",
        ]
    ]

    total_ht = Decimal("0.00")

    for ligne in devis.lignes:
        montant_ligne = ligne.quantite * ligne.prix_unitaire
        total_ht += montant_ligne

        donnees_tableau.append(
            [
                Paragraph(ligne.designation, styles["Normal"]),
                str(ligne.quantite),
                ligne.unite,
                f"{ligne.prix_unitaire:,.2f} Ar",
                f"{montant_ligne:,.2f} Ar",
            ]
        )

    tableau = Table(
        donnees_tableau,
        colWidths=[65 * mm, 18 * mm, 22 * mm, 32 * mm, 32 * mm],
        repeatRows=1,
    )

    tableau.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B2E4E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D9E2EA")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                    colors.white,
                    colors.HexColor("#F3F6F9"),
                ]),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )

    contenu.append(tableau)
    contenu.append(Spacer(1, 8 * mm))

    # Total HT
    contenu.append(
        Paragraph(
            f"<b>Total HT : {total_ht:,.2f} Ar</b>",
            styles["TexteDroite"],
        )
    )

    # Notes éventuelles
    if devis.notes:
        contenu.append(Spacer(1, 6 * mm))
        contenu.append(Paragraph("Notes", styles["Heading2"]))
        contenu.append(Paragraph(devis.notes, styles["Normal"]))

    document.build(contenu)

    return buffer.getvalue()
