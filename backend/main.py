from fastapi import FastAPI

app = FastAPI(
    title="Mini ERP Madagascar",
    version="0.1.0",
)


@app.get("/")
def accueil():
    return {
        "application": "Mini ERP Madagascar",
        "message": "API opérationnelle",
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}
