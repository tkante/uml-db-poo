"""Erreurs communes aux services."""


class ErreurService(Exception):
    """Une demande ne peut pas aboutir."""


class RessourceIntrouvable(ErreurService):
    """L'objet demandé (usager, vélo, station…) n'existe pas."""


class ConflitRessource(ErreurService):
    """L'objet existe déjà, ou la place visée est déjà prise."""