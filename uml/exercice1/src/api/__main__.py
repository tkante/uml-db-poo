"""Lancement du serveur : python -m api"""
import uvicorn

from api.serveur import charger_configuration_serveur


def lancer() -> None:
    configuration = charger_configuration_serveur()
    uvicorn.run(
        "api.application:creer_application",
        factory=True,
        host=configuration.hote,
        port=configuration.port,
        reload=configuration.rechargement,
    )


if __name__ == "__main__":
    lancer()