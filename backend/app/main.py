from fastapi import FastAPI

from app.api.v1.clients import router as clients_router
from app.api.v1.produits import router as produits_router
from app.api.v1.services import router as services_router
from app.api.v1.devis import router as devis_router
from app.api.v1.factures import router as factures_router


app = FastAPI(
    title="Mini ERP Madagascar",
    version="0.2.0",
)

app.include_router(clients_router, prefix="/api/v1")
app.include_router(produits_router, prefix="/api/v1")
app.include_router(services_router, prefix="/api/v1")
app.include_router(devis_router, prefix="/api/v1")
app.include_router(factures_router, prefix="/api/v1")


@app.get("/")
def accueil():
    return {
        "application": "Mini ERP Madagascar",
        "message": "API opérationnelle",
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}
