from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.facture import FactureCreate
from app.services.facture_service import creer_facture_acompte
from tests.test_facture_service import creer_devis_accepte


client = TestClient(app)


def test_accueil():
    reponse = client.get("/")

    assert reponse.status_code == 200
    assert reponse.json() == {
        "application": "Mini ERP Madagascar",
        "message": "API opérationnelle",
    }


def test_health_check():
    reponse = client.get("/health")

    assert reponse.status_code == 200
    assert reponse.json() == {"status": "ok"}


def test_lister_clients(client):
    reponse = client.get("/api/v1/clients")

    assert reponse.status_code == 200
    assert isinstance(reponse.json(), list)


def test_creer_client(client):
    donnees = {
        "nom": "Client Test Automatique",
        "email": "test.automatique@example.com",
        "telephone": "0340000000",
        "adresse": "Antananarivo",
        "plafond_credit": "100000.00",
    }

    reponse = client.post("/api/v1/clients", json=donnees)

    assert reponse.status_code == 201

    resultat = reponse.json()
    assert resultat["nom"] == donnees["nom"]
    assert resultat["email"] == donnees["email"]
    assert resultat["telephone"] == donnees["telephone"]
    assert resultat["adresse"] == donnees["adresse"]
    assert resultat["plafond_credit"] == "100000.00"
    assert resultat["actif"] is True
    assert isinstance(resultat["id"], int)


def test_creer_client_avec_nom_vide(client):
    donnees = {
        "nom": "",
        "email": "invalide@example.com",
    }

    reponse = client.post("/api/v1/clients", json=donnees)

    assert reponse.status_code == 422


def test_creer_produit(client):
    donnees = {
        "nom": "Produit Test Automatique",
        "description": "Produit utilisé pour les tests",
        "prix_unitaire": "25000.00",
    }

    reponse = client.post("/api/v1/produits", json=donnees)

    assert reponse.status_code == 201

    resultat = reponse.json()
    assert resultat["nom"] == donnees["nom"]
    assert resultat["description"] == donnees["description"]
    assert resultat["prix_unitaire"] == "25000.00"
    assert resultat["unite"] == "unité"
    assert resultat["actif"] is True
    assert resultat["reference"]
    assert isinstance(resultat["id"], int)


def test_creer_produit_avec_prix_negatif(client):
    donnees = {
        "nom": "Produit Prix Invalide",
        "prix_unitaire": "-100.00",
    }

    reponse = client.post("/api/v1/produits", json=donnees)

    assert reponse.status_code == 422


def test_creer_service(client):
    donnees = {
        "nom": "Service Test Automatique",
        "description": "Service utilisé pour les tests",
        "prix_unitaire": "35000.00",
    }

    reponse = client.post("/api/v1/services", json=donnees)

    assert reponse.status_code == 201

    resultat = reponse.json()
    assert resultat["nom"] == donnees["nom"]
    assert resultat["description"] == donnees["description"]
    assert resultat["prix_unitaire"] == "35000.00"
    assert resultat["unite"] == "heure"
    assert resultat["actif"] is True
    assert resultat["reference"]
    assert isinstance(resultat["id"], int)


def test_creer_service_avec_prix_negatif(client):
    donnees = {
        "nom": "Service Prix Invalide",
        "prix_unitaire": "-100.00",
    }

    reponse = client.post("/api/v1/services", json=donnees)

    assert reponse.status_code == 422


def test_creer_devis_avec_produit_et_service(client):
    # 1. Créer un client de test
    reponse_client = client.post(
        "/api/v1/clients",
        json={
            "nom": "Client Devis Automatique",
            "email": "client.devis.automatique@example.com",
        },
    )
    assert reponse_client.status_code == 201
    client_id = reponse_client.json()["id"]

    # 2. Créer un produit de test
    reponse_produit = client.post(
        "/api/v1/produits",
        json={
            "nom": "Produit pour devis",
            "prix_unitaire": "10000.00",
        },
    )
    assert reponse_produit.status_code == 201
    produit = reponse_produit.json()

    # 3. Créer un service de test
    reponse_service = client.post(
        "/api/v1/services",
        json={
            "nom": "Service pour devis",
            "prix_unitaire": "25000.00",
        },
    )
    assert reponse_service.status_code == 201
    service = reponse_service.json()

    # 4. Créer un devis avec les deux lignes
    reponse_devis = client.post(
        "/api/v1/devis",
        json={
            "client_id": client_id,
            "date_validite": "2026-12-31",
            "notes": "Test automatique de création",
            "lignes": [
                {
                    "produit_id": produit["id"],
                    "quantite": "2",
                },
                {
                    "service_id": service["id"],
                    "quantite": "3",
                },
            ],
        },
    )

    # 5. Vérifier la réponse
    assert reponse_devis.status_code == 201, reponse_devis.text
    devis = reponse_devis.json()

    assert devis["numero"].startswith("DEV-")
    assert devis["client_id"] == client_id
    assert devis["statut"] == "BROUILLON"
    assert devis["date_validite"] == "2026-12-31"
    assert devis["notes"] == "Test automatique de création"
    assert len(devis["lignes"]) == 2

    # 6. Vérifier les informations copiées depuis le catalogue
    ligne_produit = next(
        ligne
        for ligne in devis["lignes"]
        if ligne["produit_id"] == produit["id"]
    )
    assert ligne_produit["reference_produit"] == produit["reference"]
    assert ligne_produit["designation"] == produit["nom"]
    assert ligne_produit["prix_unitaire"] == "10000.00"

    ligne_service = next(
        ligne
        for ligne in devis["lignes"]
        if ligne["service_id"] == service["id"]
    )
    assert ligne_service["reference_service"] == service["reference"]
    assert ligne_service["designation"] == service["nom"]
    assert ligne_service["prix_unitaire"] == "25000.00"

    # 7. Vérifier le total HT : (2 × 10 000) + (3 × 25 000)
    assert devis["total_ht"] == "95000.00"


def test_creer_devis_avec_client_inexistant(client):
    reponse = client.post(
        "/api/v1/devis",
        json={
            "client_id": 999999,
            "lignes": [
                {
                    "produit_id": 1,
                    "quantite": "1",
                }
            ],
        },
    )

    assert reponse.status_code == 400, reponse.text


def test_creer_devis_avec_produit_inexistant(client):
    # Créer d'abord un client valide
    reponse_client = client.post(
        "/api/v1/clients",
        json={
            "nom": "Client Produit Inexistant",
            "email": "client.produit.inexistant@example.com",
        },
    )
    assert reponse_client.status_code == 201
    client_id = reponse_client.json()["id"]

    reponse = client.post(
        "/api/v1/devis",
        json={
            "client_id": client_id,
            "lignes": [
                {
                    "produit_id": 999999,
                    "quantite": "1",
                }
            ],
        },
    )

    assert reponse.status_code == 400, reponse.text


def test_creer_devis_avec_quantite_invalide(client):
    reponse = client.post(
        "/api/v1/devis",
        json={
            "client_id": 1,
            "lignes": [
                {
                    "produit_id": 1,
                    "quantite": "0",
                }
            ],
        },
    )

    assert reponse.status_code == 422, reponse.text


def test_ligne_devis_avec_produit_et_service(client):
    reponse = client.post(
        "/api/v1/devis",
        json={
            "client_id": 1,
            "lignes": [
                {
                    "produit_id": 1,
                    "service_id": 1,
                    "quantite": "1",
                }
            ],
        },
    )

    assert reponse.status_code == 422, reponse.text


def creer_devis_test(client):
    """Crée les données nécessaires et retourne un devis en brouillon."""

    reponse_client = client.post(
        "/api/v1/clients",
        json={
            "nom": "Client Modification Devis",
            "email": "client.modification.devis@example.com",
        },
    )
    assert reponse_client.status_code == 201, reponse_client.text
    client_id = reponse_client.json()["id"]

    reponse_produit = client.post(
        "/api/v1/produits",
        json={
            "nom": "Produit Modification Devis",
            "prix_unitaire": "10000.00",
        },
    )
    assert reponse_produit.status_code == 201, reponse_produit.text
    produit_id = reponse_produit.json()["id"]

    reponse_devis = client.post(
        "/api/v1/devis",
        json={
            "client_id": client_id,
            "notes": "Notes initiales",
            "lignes": [
                {
                    "produit_id": produit_id,
                    "quantite": "2",
                }
            ],
        },
    )
    assert reponse_devis.status_code == 201, reponse_devis.text

    return reponse_devis.json(), produit_id


def test_modifier_devis_brouillon(client):
    devis, _ = creer_devis_test(client)

    reponse = client.put(
        f"/api/v1/devis/{devis['id']}",
        json={
            "notes": "Notes modifiées",
            "date_validite": "2026-12-31",
        },
    )

    assert reponse.status_code == 200, reponse.text
    resultat = reponse.json()
    assert resultat["notes"] == "Notes modifiées"
    assert resultat["date_validite"] == "2026-12-31"
    assert resultat["statut"] == "BROUILLON"


def test_envoyer_devis_brouillon(client):
    devis, _ = creer_devis_test(client)

    reponse = client.patch(
        f"/api/v1/devis/{devis['id']}/statut",
        json={"statut": "ENVOYE"},
    )

    assert reponse.status_code == 200, reponse.text
    assert reponse.json()["statut"] == "ENVOYE"


def test_refuser_modification_devis_envoye(client):
    devis, _ = creer_devis_test(client)

    reponse_statut = client.patch(
        f"/api/v1/devis/{devis['id']}/statut",
        json={"statut": "ENVOYE"},
    )
    assert reponse_statut.status_code == 200, reponse_statut.text

    reponse = client.put(
        f"/api/v1/devis/{devis['id']}",
        json={"notes": "Modification interdite"},
    )

    assert reponse.status_code == 400, reponse.text
    assert "brouillon" in reponse.json()["detail"].lower()


def test_accepter_devis_envoye(client):
    devis, _ = creer_devis_test(client)

    reponse_envoi = client.patch(
        f"/api/v1/devis/{devis['id']}/statut",
        json={"statut": "ENVOYE"},
    )
    assert reponse_envoi.status_code == 200, reponse_envoi.text

    reponse_acceptation = client.patch(
        f"/api/v1/devis/{devis['id']}/statut",
        json={"statut": "ACCEPTE"},
    )

    assert reponse_acceptation.status_code == 200, reponse_acceptation.text
    assert reponse_acceptation.json()["statut"] == "ACCEPTE"


def test_refuser_transition_brouillon_vers_accepte(client):
    devis, _ = creer_devis_test(client)

    reponse = client.patch(
        f"/api/v1/devis/{devis['id']}/statut",
        json={"statut": "ACCEPTE"},
    )

    assert reponse.status_code == 400, reponse.text


def test_refuser_modification_devis_inexistant(client):
    reponse = client.put(
        "/api/v1/devis/999999",
        json={"notes": "Test"},
    )

    assert reponse.status_code == 400, reponse.text


def test_telecharger_pdf_devis(client):
    devis, _ = creer_devis_test(client)

    reponse = client.get(
        f"/api/v1/devis/{devis['id']}/pdf"
    )

    assert reponse.status_code == 200, reponse.text
    assert reponse.headers["content-type"] == "application/pdf"
    assert reponse.content.startswith(b"%PDF-")
    assert len(reponse.content) > 100


def test_telecharger_pdf_devis_inexistant(client):
    reponse = client.get("/api/v1/devis/999999/pdf")

    assert reponse.status_code == 404


def creer_facture_emise_pour_test_api(client, db_session):
    """Crée une facture émise de 6 000 Ar TTC pour les tests API."""
    devis = creer_devis_accepte(client)

    donnees = FactureCreate(
        devis_id=devis["id"],
        type="ACOMPTE",
        taux_tva=Decimal("20"),
        mode_acompte="POURCENTAGE",
        valeur_acompte=Decimal("25"),
    )

    facture = creer_facture_acompte(db_session, donnees)
    facture.statut = "EMISE"
    db_session.commit()
    db_session.refresh(facture)

    return facture


def test_api_enregistrer_paiement_partiel(client, db_session):
    facture = creer_facture_emise_pour_test_api(client, db_session)

    reponse = client.post(
        f"/api/v1/factures/{facture.id}/paiements",
        json={
            "montant": "2000.00",
            "mode_paiement": "VIREMENT",
            "reference_paiement": "VIR-TEST-001",
        },
    )

    assert reponse.status_code == 201, reponse.text
    paiement = reponse.json()

    assert paiement["facture_id"] == facture.id
    assert paiement["montant"] == "2000.00"
    assert paiement["mode_paiement"] == "VIREMENT"
    assert paiement["reference_paiement"] == "VIR-TEST-001"

    reponse_facture = client.get(
        f"/api/v1/factures/{facture.id}"
    )

    assert reponse_facture.status_code == 200
    resultat = reponse_facture.json()

    assert resultat["statut"] == "PARTIELLEMENT_PAYEE"
    assert resultat["solde_du"] == "4000.00"
    assert len(resultat["paiements"]) == 1


def test_api_refuser_paiement_superieur_au_solde(client, db_session):
    facture = creer_facture_emise_pour_test_api(client, db_session)

    reponse = client.post(
        f"/api/v1/factures/{facture.id}/paiements",
        json={
            "montant": "6000.01",
            "mode_paiement": "VIREMENT",
        },
    )

    assert reponse.status_code == 400, reponse.text
    assert "dépasse le solde" in reponse.json()["detail"]

    reponse_facture = client.get(
        f"/api/v1/factures/{facture.id}"
    )

    assert reponse_facture.status_code == 200
    resultat = reponse_facture.json()

    assert resultat["statut"] == "EMISE"
    assert resultat["solde_du"] == "6000.00"
    assert resultat["paiements"] == []


def test_api_refuser_paiement_nul_ou_negatif(client, db_session):
    facture = creer_facture_emise_pour_test_api(client, db_session)

    for montant in ("0.00", "-100.00"):
        reponse = client.post(
            f"/api/v1/factures/{facture.id}/paiements",
            json={
                "montant": montant,
                "mode_paiement": "VIREMENT",
            },
        )

        assert reponse.status_code == 422, reponse.text

    reponse_facture = client.get(
        f"/api/v1/factures/{facture.id}"
    )

    assert reponse_facture.status_code == 200
    resultat = reponse_facture.json()

    assert resultat["statut"] == "EMISE"
    assert resultat["solde_du"] == "6000.00"
    assert resultat["paiements"] == []


def test_api_refuser_paiement_sur_facture_inexistante(client):
    reponse = client.post(
        "/api/v1/factures/999999/paiements",
        json={
            "montant": "1000.00",
            "mode_paiement": "VIREMENT",
        },
    )

    assert reponse.status_code == 404, reponse.text



def test_api_paiements_successifs_regler_facture(
    client, db_session
):
    facture = creer_facture_emise_pour_test_api(
        client, db_session
    )

    url = f"/api/v1/factures/{facture.id}/paiements"

    premier_paiement = client.post(
        url,
        json={
            "montant": "2000.00",
            "mode_paiement": "VIREMENT",
        },
    )

    assert premier_paiement.status_code == 201, premier_paiement.text

    reponse = client.get(
        f"/api/v1/factures/{facture.id}"
    )
    assert reponse.status_code == 200
    resultat = reponse.json()

    assert resultat["statut"] == "PARTIELLEMENT_PAYEE"
    assert resultat["solde_du"] == "4000.00"
    assert len(resultat["paiements"]) == 1

    second_paiement = client.post(
        url,
        json={
            "montant": "4000.00",
            "mode_paiement": "VIREMENT",
        },
    )

    assert second_paiement.status_code == 201, second_paiement.text

    reponse = client.get(
        f"/api/v1/factures/{facture.id}"
    )
    assert reponse.status_code == 200
    resultat = reponse.json()

    assert resultat["statut"] == "PAYEE"
    assert resultat["solde_du"] == "0.00"
    assert len(resultat["paiements"]) == 2


def test_api_refuser_paiement_sur_facture_annulee(
    client, db_session
):
    facture = creer_facture_emise_pour_test_api(
        client, db_session
    )

    facture.statut = "ANNULEE"
    db_session.commit()

    reponse = client.post(
        f"/api/v1/factures/{facture.id}/paiements",
        json={
            "montant": "1000.00",
            "mode_paiement": "VIREMENT",
        },
    )

    assert reponse.status_code == 400, reponse.text
    assert "annulée" in reponse.json()["detail"].lower()

    reponse_facture = client.get(
        f"/api/v1/factures/{facture.id}"
    )

    assert reponse_facture.status_code == 200
    resultat = reponse_facture.json()

    assert resultat["statut"] == "ANNULEE"
    assert resultat["paiements"] == []


def test_api_refuser_paiement_sur_facture_deja_payee(
    client, db_session
):
    facture = creer_facture_emise_pour_test_api(
        client, db_session
    )

    facture.statut = "PAYEE"
    db_session.commit()

    reponse = client.post(
        f"/api/v1/factures/{facture.id}/paiements",
        json={
            "montant": "1000.00",
            "mode_paiement": "VIREMENT",
        },
    )

    assert reponse.status_code == 400, reponse.text
    assert "entièrement payée" in reponse.json()["detail"].lower()

    reponse_facture = client.get(
        f"/api/v1/factures/{facture.id}"
    )

    assert reponse_facture.status_code == 200
    resultat = reponse_facture.json()

    assert resultat["statut"] == "PAYEE"
    assert resultat["paiements"] == []


def test_telecharger_pdf_facture(client, db_session):
    facture = creer_facture_emise_pour_test_api(client, db_session)

    reponse = client.get(
        f"/api/v1/factures/{facture.id}/pdf"
    )

    assert reponse.status_code == 200, reponse.text
    assert reponse.headers["content-type"] == "application/pdf"
    assert reponse.content.startswith(b"%PDF-")
    assert len(reponse.content) > 100
    assert f"facture_{facture.numero}.pdf" in (
        reponse.headers["content-disposition"]
    )


def test_telecharger_pdf_facture_inexistante(client):
    reponse = client.get("/api/v1/factures/999999/pdf")

    assert reponse.status_code == 404
