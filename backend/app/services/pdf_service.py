from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape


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
from app.models.facture import Facture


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



def formater_montant(montant: Decimal) -> str:
    """Formate un montant en ariary avec les conventions françaises."""
    valeur = f"{montant:,.2f}"
    valeur = valeur.replace(",", " ").replace(".", ",")
    return f"{valeur} Ar"


def generer_pdf_facture(facture: Facture, client: Client) -> bytes:
    """Génère un PDF professionnel pour une facture."""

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
            name="TitreFacture",
            parent=styles["Title"],
            textColor=colors.HexColor("#0B2E4E"),
            alignment=TA_CENTER,
            fontSize=22,
            spaceAfter=14,
        )
    )

    styles.add(
        ParagraphStyle(
            name="TexteDroiteFacture",
            parent=styles["Normal"],
            alignment=TA_RIGHT,
        )
    )

    contenu = []

    # En-tête de la facture
    contenu.append(Paragraph("FACTURE", styles["TitreFacture"]))
    contenu.append(
        Paragraph(
            f"<b>Numéro :</b> {escape(facture.numero)}",
            styles["Normal"],
        )
    )
    contenu.append(
        Paragraph(
            f"<b>Type :</b> {escape(facture.type)}",
            styles["Normal"],
        )
    )
    contenu.append(
        Paragraph(
            f"<b>Statut :</b> {escape(facture.statut)}",
            styles["Normal"],
        )
    )
    contenu.append(
        Paragraph(
            f"<b>Date de facture :</b> "
            f"{facture.date_facture.strftime('%d/%m/%Y')}",
            styles["Normal"],
        )
    )

    if facture.date_echeance:
        contenu.append(
            Paragraph(
                f"<b>Date d'échéance :</b> "
                f"{facture.date_echeance.strftime('%d/%m/%Y')}",
                styles["Normal"],
            )
        )

    contenu.append(Spacer(1, 8 * mm))

    # Coordonnées du client
    contenu.append(Paragraph("CLIENT", styles["Heading2"]))
    contenu.append(
        Paragraph(
            f"<b>{escape(client.nom)}</b>",
            styles["Normal"],
        )
    )

    if client.adresse:
        contenu.append(
            Paragraph(escape(client.adresse), styles["Normal"])
        )

    if client.email:
        contenu.append(
            Paragraph(escape(client.email), styles["Normal"])
        )

    if client.telephone:
        contenu.append(
            Paragraph(escape(client.telephone), styles["Normal"])
        )

    contenu.append(Spacer(1, 8 * mm))

    # Détail des lignes facturées
    donnees_tableau = [
        [
            "Désignation",
            "Qté",
            "Unité",
            "Prix unitaire HT",
            "TVA",
            "Total HT",
        ]
    ]

    for ligne in facture.lignes:
        quantite = format(ligne.quantite.normalize(), "f")

        donnees_tableau.append(
            [
                Paragraph(escape(ligne.designation), styles["Normal"]),
                quantite,
                escape(ligne.unite),
                formater_montant(ligne.prix_unitaire),
                f"{ligne.taux_tva} %",
                formater_montant(ligne.montant_ht),
            ]
        )

    tableau = Table(
        donnees_tableau,
        colWidths=[
            52 * mm,
            13 * mm,
            17 * mm,
            30 * mm,
            16 * mm,
            34 * mm,
        ],

        repeatRows=1,
    )

    tableau.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0B2E4E"),
                ),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor("#D9E2EA"),
                ),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#F3F6F9")],
                ),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )

    contenu.append(tableau)
    contenu.append(Spacer(1, 8 * mm))

    # Récapitulatif financier
    contenu.append(
        Paragraph(
            f"<b>Total HT : {formater_montant(facture.total_ht)}</b>",
            styles["TexteDroiteFacture"],
        )
    )
    contenu.append(
        Paragraph(
            f"<b>TVA ({facture.taux_tva} %) : "
            f"{formater_montant(facture.montant_tva)}</b>",
            styles["TexteDroiteFacture"],
        )
    )
    contenu.append(
        Paragraph(
            f"<b>Total TTC : {formater_montant(facture.total_ttc)}</b>",
            styles["TexteDroiteFacture"],
        )
    )

    # Paiements enregistrés
    contenu.append(Spacer(1, 6 * mm))
    contenu.append(Paragraph("PAIEMENTS", styles["Heading2"]))

    if facture.paiements:
        donnees_paiements = [
            ["Date", "Mode", "Référence", "Montant"]
        ]

        for paiement in facture.paiements:
            date_paiement = paiement.date_paiement.strftime("%d/%m/%Y")
            reference = escape(paiement.reference_paiement or "—")

            donnees_paiements.append(
                [
                    date_paiement,
                    escape(paiement.mode_paiement),
                    Paragraph(reference, styles["Normal"]),
                    formater_montant(paiement.montant),
                ]
            )

        tableau_paiements = Table(
            donnees_paiements,
            colWidths=[28 * mm, 32 * mm, 60 * mm, 38 * mm],

            repeatRows=1,
        )

        tableau_paiements.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#1A6B8A"),
                    ),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.HexColor("#D9E2EA"),
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (3, 1), (3, -1), "RIGHT"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )

        contenu.append(tableau_paiements)
    else:
        contenu.append(
            Paragraph("Aucun paiement enregistré.", styles["Normal"])
        )

    total_paye = sum(
        (paiement.montant for paiement in facture.paiements),
        Decimal("0.00"),
    )

    contenu.append(Spacer(1, 4 * mm))
    contenu.append(
        Paragraph(
            f"<b>Total payé : {formater_montant(total_paye)}</b>",
            styles["TexteDroiteFacture"],
        )
    )
    contenu.append(
        Paragraph(
            f"<b>Solde dû : {formater_montant(facture.solde_du)}</b>",
            styles["TexteDroiteFacture"],
        )
    )

    # Notes éventuelles
    if facture.notes:
        contenu.append(Spacer(1, 6 * mm))
        contenu.append(Paragraph("Notes", styles["Heading2"]))
        contenu.append(
            Paragraph(escape(facture.notes).replace("\n", "<br/>"), styles["Normal"])
        )

    document.build(contenu)

    return buffer.getvalue()
