"""Erreurs communes aux services."""


class ErreurService(Exception):
    """Une demande ne peut pas aboutir (objet inconnu, doublon…)."""