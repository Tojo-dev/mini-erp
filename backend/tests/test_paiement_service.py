
from decimal import Decimal

import pytest

from app.models.facture import Facture
from app.schemas.facture import FactureCreate
from app.schemas.paiement import PaiementCreate
from app.services.facture_service import creer_facture_acompte
from app.services.paiement_service import enregistrer_paiement

from tests.test_facture_service import creer_devis_accepte


def creer_facture_emise(client, db_session) -> Facture:
    """Prépare une facture émise de 6 000 Ar TTC."""

    devis = creer_devis_accepte(client)

    donnees = FactureCreate(
        devis_id=devis["id"],
        type="ACOMPTE",
        taux_tva=Decimal("20"),
        mode_acompte="POURCENTAGE",
        valeur_acompte=Decimal("25"),
    )

    facture = creer_facture_acompte(db_session, donnees)

    # Préparation de la facture pour les tests de paiement.
    facture.statut = "EMISE"
    db_session.commit()
    db_session.refresh(facture)

    return facture


def test_enregistrer_paiement_partiel(client, db_session):
    facture = creer_facture_emise(client, db_session)

    donnees = PaiementCreate(
        montant=Decimal("2000.00"),
        mode_paiement="ESPECES",
    )

    paiement = enregistrer_paiement(
        db_session,
        facture.id,
        donnees,
    )

    facture = db_session.get(Facture, facture.id)

    assert paiement.montant == Decimal("2000.00")
    assert facture.statut == "PARTIELLEMENT_PAYEE"
    assert facture.solde_du == Decimal("4000.00")


def test_enregistrer_paiement_complet(client, db_session):
    facture = creer_facture_emise(client, db_session)

    donnees = PaiementCreate(
        montant=Decimal("6000.00"),
        mode_paiement="VIREMENT",
    )

    enregistrer_paiement(db_session, facture.id, donnees)

    facture = db_session.get(Facture, facture.id)

    assert facture.statut == "PAYEE"
    assert facture.solde_du == Decimal("0.00")


def test_refuser_paiement_superieur_au_solde(client, db_session):
    facture = creer_facture_emise(client, db_session)
    facture_id = facture.id


    donnees = PaiementCreate(
        montant=Decimal("6000.01"),
        mode_paiement="ESPECES",
    )

    with pytest.raises(ValueError, match="dépasse le solde"):
        enregistrer_paiement(db_session, facture_id, donnees)

    facture_apres = db_session.get(Facture, facture_id)

    assert facture_apres is not None
    assert facture_apres.statut == "EMISE"
    assert facture_apres.solde_du == Decimal("6000.00")



def test_refuser_paiement_sur_facture_brouillon(client, db_session):
    devis = creer_devis_accepte(client)

    donnees_facture = FactureCreate(
        devis_id=devis["id"],
        type="ACOMPTE",
        taux_tva=Decimal("20"),
        mode_acompte="POURCENTAGE",
        valeur_acompte=Decimal("25"),
    )

    facture = creer_facture_acompte(db_session, donnees_facture)

    donnees_paiement = PaiementCreate(
        montant=Decimal("1000.00"),
        mode_paiement="ESPECES",
    )

    with pytest.raises(ValueError, match="brouillon"):
        enregistrer_paiement(
            db_session,
            facture.id,
            donnees_paiement,
        )
