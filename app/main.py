from fastapi import FastAPI

app = FastAPI(title="Breakthrough AI Challenge - Equipo 08")


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "project": "Breakthrough 5x5 AI",
        "team": "Equipo 08 - UNET",
    }