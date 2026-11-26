
from decimal import Decimal

import pytest

from app.schemas.facture import FactureCreate
from app.services.facture_service import (
    creer_facture_acompte,
    emettre_facture,
)

from tests.test_facture_service import creer_devis_accepte


def creer_facture_brouillon(client, db_session):
    devis = creer_devis_accepte(client)

    donnees = FactureCreate(
        devis_id=devis["id"],
        type="ACOMPTE",
        taux_tva=Decimal("20"),
        mode_acompte="POURCENTAGE",
        valeur_acompte=Decimal("25"),
    )

    return creer_facture_acompte(db_session, donnees)


def test_emettre_facture_brouillon(client, db_session):
    facture = creer_facture_brouillon(client, db_session)

    facture_emise = emettre_facture(
        db_session,
        facture.id,
    )

    assert facture_emise.statut == "EMISE"
    assert facture_emise.emise_le is not None
    assert facture_emise.total_ttc == Decimal("6000.00")


def test_refuser_reemission_facture(client, db_session):
    facture = creer_facture_brouillon(client, db_session)

    emettre_facture(db_session, facture.id)

    with pytest.raises(
        ValueError,
        match="brouillon",
    ):
        emettre_facture(db_session, facture.id)


def test_refuser_emission_facture_inexistante(db_session):
    with pytest.raises(
        ValueError,
        match="n'existe pas",
    ):
        emettre_facture(db_session, 999999999)
