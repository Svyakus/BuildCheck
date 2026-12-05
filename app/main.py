from fastapi import FastAPI

from app.routers import components, builds, analytics


app = FastAPI(
    title="BuildCheck",
    description="Веб-сервис проверки совместимости комплектующих ПК",
    version="1.0.0"
)

app.include_router(components.router)
app.include_router(builds.router)
app.include_router(analytics.router)


@app.get("/", tags=["Главная"])
def root():
    return {
        "name": "BuildCheck",
        "version": "1.0.0",
        "status": "running"
    }
