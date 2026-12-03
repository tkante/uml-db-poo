"""Erreurs du domaine."""


class RegleMetierViolee(ValueError):
    """Une règle métier interdit l'opération demandée (transition d'état, course en cours…)."""