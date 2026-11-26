
from decimal import Decimal

import pytest

from app.schemas.facture import FactureCreate
from app.services.facture_service import creer_facture_acompte


def creer_devis_accepte(client):
    """Crée un client, un produit et un devis accepté."""

    reponse_client = client.post(
        "/api/v1/clients",
        json={
            "nom": "Client Test Facturation",
            "email": "client.facturation@example.com",
        },
    )
    assert reponse_client.status_code == 201, reponse_client.text
    client_id = reponse_client.json()["id"]

    reponse_produit = client.post(
        "/api/v1/produits",
        json={
            "nom": "Produit Test Facturation",
            "prix_unitaire": "10000.00",
        },
    )
    assert reponse_produit.status_code == 201, reponse_produit.text
    produit_id = reponse_produit.json()["id"]

    reponse_devis = client.post(
        "/api/v1/devis",
        json={
            "client_id": client_id,
            "lignes": [
                {
                    "produit_id": produit_id,
                    "quantite": "2",
                }
            ],
        },
    )
    assert reponse_devis.status_code == 201, reponse_devis.text
    devis = reponse_devis.json()

    # Un devis doit être envoyé avant de pouvoir être accepté.
    reponse = client.patch(
        f"/api/v1/devis/{devis['id']}/statut",
        json={"statut": "ENVOYE"},
    )
    assert reponse.status_code == 200, reponse.text

    reponse = client.patch(
        f"/api/v1/devis/{devis['id']}/statut",
        json={"statut": "ACCEPTE"},
    )
    assert reponse.status_code == 200, reponse.text

    return devis


def test_creer_acompte_pourcentage(client, db_session):
    devis = creer_devis_accepte(client)

    donnees = FactureCreate(
        devis_id=devis["id"],
        type="ACOMPTE",
        taux_tva=Decimal("20"),
        mode_acompte="POURCENTAGE",
        valeur_acompte=Decimal("25"),
    )

    facture = creer_facture_acompte(db_session, donnees)

    assert facture.type == "ACOMPTE"
    assert facture.statut == "BROUILLON"
    assert facture.total_ht == Decimal("5000.00")
    assert facture.montant_tva == Decimal("1000.00")
    assert facture.total_ttc == Decimal("6000.00")
    assert facture.solde_du == Decimal("6000.00")


def test_creer_acompte_montant_fixe(client, db_session):
    devis = creer_devis_accepte(client)

    donnees = FactureCreate(
        devis_id=devis["id"],
        type="ACOMPTE",
        taux_tva=Decimal("20"),
        mode_acompte="MONTANT",
        valeur_acompte=Decimal("7000"),
    )

    facture = creer_facture_acompte(db_session, donnees)

    assert facture.total_ht == Decimal("7000.00")
    assert facture.montant_tva == Decimal("1400.00")
    assert facture.total_ttc == Decimal("8400.00")


def test_refuser_acompte_superieur_au_restant(client, db_session):
    devis = creer_devis_accepte(client)

    donnees = FactureCreate(
        devis_id=devis["id"],
        type="ACOMPTE",
        taux_tva=Decimal("20"),
        mode_acompte="MONTANT",
        valeur_acompte=Decimal("20001"),
    )

    with pytest.raises(ValueError, match="dépasse"):
        creer_facture_acompte(db_session, donnees)


def test_refuser_acompte_sur_devis_non_accepte(client, db_session):
    devis = creer_devis_accepte(client)

    # On crée ici un autre devis qui reste en brouillon.
    reponse_client = client.post(
        "/api/v1/clients",
        json={
            "nom": "Client Devis Brouillon",
            "email": "client.brouillon@example.com",
        },
    )
    assert reponse_client.status_code == 201, reponse_client.text
    client_id = reponse_client.json()["id"]

    reponse_produit = client.post(
        "/api/v1/produits",
        json={
            "nom": "Produit Devis Brouillon",
            "prix_unitaire": "10000.00",
        },
    )
    assert reponse_produit.status_code == 201, reponse_produit.text
    produit_id = reponse_produit.json()["id"]

    reponse_devis = client.post(
        "/api/v1/devis",
        json={
            "client_id": client_id,
            "lignes": [
                {
                    "produit_id": produit_id,
                    "quantite": "2",
                }
            ],
        },
    )
    assert reponse_devis.status_code == 201, reponse_devis.text
    devis_brouillon = reponse_devis.json()

    donnees = FactureCreate(
        devis_id=devis_brouillon["id"],
        type="ACOMPTE",
        taux_tva=Decimal("20"),
        mode_acompte="POURCENTAGE",
        valeur_acompte=Decimal("25"),
    )

    with pytest.raises(ValueError, match="devis accepté"):
        creer_facture_acompte(db_session, donnees)
