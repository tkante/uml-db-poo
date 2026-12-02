"""Mappers : conversion entre objets métier (models) et lignes de tables (persistence.orm)."""
from __future__ import annotations

from typing import Any

from models.course import Course, Paiement
from models.forfait import Forfait
from models.parc import Borne, Station, Velo
from models.personnes import Technicien, Usager
from persistence.orm import (
    BorneOrm, CourseOrm, ForfaitOrm, PaiementOrm, SignalementOrm, StationOrm,
    TechnicienOrm, UsagerOrm, VeloOrm,
)

class ErreurMapping(Exception):
    """Un objet métier en référence un autre qui n'a pas encore été enregistré."""

class CarteIdentite:
    """Garantit qu'une ligne de table correspond à UN SEUL objet métier, et inversement."""

    def __init__(self) -> None:
        self._par_orm: dict[int, tuple[Any, Any]] = {}
        self._par_objet: dict[int, tuple[Any, Any]] = {}

    def associer(self, objet: Any, orm: Any) -> None:
        self._par_orm[id(orm)] = (orm, objet)
        self._par_objet[id(objet)] = (objet, orm)

    def objet_de(self, orm: Any) -> Any | None:
        paire = self._par_orm.get(id(orm))
        return paire[1] if paire else None

    def orm_de(self, objet: Any) -> Any | None:
        paire = self._par_objet.get(id(objet))
        return paire[1] if paire else None

    def orm_obligatoire(self, objet: Any, description: str) -> Any:
        orm = self.orm_de(objet)
        if orm is None:
            raise ErreurMapping(f"{description} doit être enregistré(e) avant.")
        return orm


class Mappeur:
    """Traduit dans les deux sens, en s'appuyant sur une carte d'identité commune."""

    def __init__(self, carte: CarteIdentite | None = None) -> None:
        self.carte = carte if carte is not None else CarteIdentite()

    # ----------------------------- Forfait -----------------------------
    def forfait_vers_domaine(self, orm: ForfaitOrm) -> Forfait:
        forfait = self.carte.objet_de(orm)
        if forfait is None:
            forfait = Forfait(orm.libelle, orm.duree_incluse_min, orm.tarif_minute_supp)
            self.carte.associer(forfait, orm)
        return forfait

    def forfait_vers_orm(self, forfait: Forfait, orm: ForfaitOrm) -> ForfaitOrm:
        orm.libelle = forfait.libelle
        orm.duree_incluse_min = forfait.duree_incluse_min
        orm.tarif_minute_supp = forfait.tarif_minute_supp
        self.carte.associer(forfait, orm)
        return orm

    # ------------------------- Station et bornes -------------------------
    def station_vers_domaine(self, orm: StationOrm) -> Station:
        station = self.carte.objet_de(orm)
        if station is not None:
            return station
        station = Station(orm.nom, orm.adresse, nb_bornes=len(orm.bornes))
        self.carte.associer(station, orm)
        for borne, borne_orm in zip(station.bornes, orm.bornes):
            borne.numero = borne_orm.numero
            borne.en_service = borne_orm.en_service
            self.carte.associer(borne, borne_orm)
            if borne_orm.velo is not None:
                velo = self._velo_seul(borne_orm.velo)
                borne.velo, velo.borne = velo, borne    # reconstitution de l'état
        return station

    def station_vers_orm(self, station: Station, orm: StationOrm) -> StationOrm:
        orm.nom = station.nom
        orm.adresse = station.adresse
        bornes_orm = {borne_orm.numero: borne_orm for borne_orm in orm.bornes}
        for borne in station.bornes:
            borne_orm = bornes_orm.get(borne.numero)
            if borne_orm is None:
                borne_orm = BorneOrm(numero=borne.numero)
                orm.bornes.append(borne_orm)
            borne_orm.en_service = borne.en_service
            self.carte.associer(borne, borne_orm)
        self.carte.associer(station, orm)
        return orm

    def borne_vers_domaine(self, orm: BorneOrm) -> Borne:
        self.station_vers_domaine(orm.station)
        return self.carte.objet_de(orm)

    # ------------------------------- Vélo -------------------------------
    def _velo_seul(self, orm: VeloOrm) -> Velo:
        velo = self.carte.objet_de(orm)
        if velo is None:
            velo = Velo(orm.numero, orm.etat)
            self.carte.associer(velo, orm)
        return velo

    def velo_vers_domaine(self, orm: VeloOrm) -> Velo:
        if orm.borne is not None:
            self.station_vers_domaine(orm.borne.station)   # relie aussi le vélo à sa borne
        return self._velo_seul(orm)

    def velo_vers_orm(self, velo: Velo, orm: VeloOrm) -> VeloOrm:
        orm.numero = velo.numero
        orm.etat = velo.etat
        orm.borne = (
            None if velo.borne is None
            else self.carte.orm_obligatoire(velo.borne, "La station de ce vélo")
        )
        self.carte.associer(velo, orm)
        return orm

        # ------------------------------ Usager ------------------------------
    def usager_vers_domaine(self, orm: UsagerOrm) -> Usager:
        usager = self.carte.objet_de(orm)
        if usager is not None:
            return usager
        usager = Usager(
            orm.identifiant, orm.nom, orm.prenom,
            email=orm.email,
            forfait=self.forfait_vers_domaine(orm.forfait),
            numero_carte_abonne=orm.numero_carte_abonne,
        )
        self.carte.associer(usager, orm)
        for course_orm in orm.courses:          # chaque Course s'ajoute à usager.courses
            self.course_vers_domaine(course_orm)
        return usager

    def usager_vers_orm(self, usager: Usager, orm: UsagerOrm) -> UsagerOrm:
        orm.identifiant = usager.identifiant
        orm.nom = usager.nom
        orm.prenom = usager.prenom
        orm.email = usager.email
        orm.numero_carte_abonne = usager.numero_carte_abonne
        orm.forfait = self.carte.orm_obligatoire(usager.forfait, "Le forfait de l'usager")
        self.carte.associer(usager, orm)
        return orm

    # ---------------------------- Technicien ----------------------------
    def technicien_vers_domaine(self, orm: TechnicienOrm) -> Technicien:
        technicien = self.carte.objet_de(orm)
        if technicien is not None:
            return technicien
        technicien = Technicien(orm.identifiant, orm.nom, orm.prenom, matricule=orm.matricule)
        self.carte.associer(technicien, orm)
        for signalement in orm.signalements:
            technicien.signalements[self.velo_vers_domaine(signalement.velo)] = signalement.motif
        return technicien

    def technicien_vers_orm(self, technicien: Technicien, orm: TechnicienOrm) -> TechnicienOrm:
        orm.identifiant = technicien.identifiant
        orm.nom = technicien.nom
        orm.prenom = technicien.prenom
        orm.matricule = technicien.matricule
        for velo, motif in technicien.signalements.items():
            velo_orm = self.carte.orm_obligatoire(velo, f"Le vélo {velo.numero}")
            deja_connu = any(s.velo is velo_orm and s.motif == motif for s in orm.signalements)
            if not deja_connu:
                orm.signalements.append(SignalementOrm(velo=velo_orm, motif=motif))
        self.carte.associer(technicien, orm)
        return orm

    # ------------------------- Course et paiement -------------------------
    def course_vers_domaine(self, orm: CourseOrm) -> Course:
        usager = self.usager_vers_domaine(orm.usager)   # peut déjà créer cette course
        course = self.carte.objet_de(orm)
        if course is not None:
            return course
        course = Course(
            usager,
            self.velo_vers_domaine(orm.velo),
            self.borne_vers_domaine(orm.borne_depart),
            date_debut=orm.date_debut,
        )
        self.carte.associer(course, orm)
        course.date_fin = orm.date_fin
        course.borne_arrivee = (
            None if orm.borne_arrivee is None else self.borne_vers_domaine(orm.borne_arrivee)
        )
        course.prix = orm.prix
        course.etat = orm.etat
        if orm.paiement is not None:
            paiement = Paiement(orm.paiement.montant)
            paiement.date = orm.paiement.date_paiement
            paiement.confirme = orm.paiement.confirme
            course.paiement = paiement
            self.carte.associer(paiement, orm.paiement)
        return course

    def course_vers_orm(self, course: Course, orm: CourseOrm) -> CourseOrm:
        orm.usager = self.carte.orm_obligatoire(course.usager, "L'usager de la course")
        orm.velo = self.carte.orm_obligatoire(course.velo, "Le vélo de la course")
        orm.borne_depart = self.carte.orm_obligatoire(course.borne_depart, "La borne de départ")
        orm.borne_arrivee = (
            None if course.borne_arrivee is None
            else self.carte.orm_obligatoire(course.borne_arrivee, "La borne d'arrivée")
        )
        orm.date_debut = course.date_debut
        orm.date_fin = course.date_fin
        orm.prix = course.prix
        orm.etat = course.etat
        if course.paiement is not None:
            paiement_orm = self.carte.orm_de(course.paiement) or PaiementOrm()
            paiement_orm.montant = course.paiement.montant
            paiement_orm.date_paiement = course.paiement.date
            paiement_orm.confirme = course.paiement.confirme
            orm.paiement = paiement_orm
            self.carte.associer(course.paiement, paiement_orm)
        self.carte.associer(course, orm)
        return orm