"""Modèles ORM : la description des tables du MPD en Python (SQLAlchemy 2.x).

Étapes 2 et 3 : tables (modèles SQLAlchemy).
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint, DateTime, Enum, ForeignKey, Identity, Index, Numeric, String, func, text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from models.etats import EtatCourse, EtatVelo

class Base(DeclarativeBase):
    """Classe mère de toutes les tables : elle regroupe leurs métadonnées."""


# ---------------------------------------------------------------------
# Offre tarifaire
# ---------------------------------------------------------------------
class ForfaitOrm(Base):
    __tablename__ = "forfait"
    __table_args__ = (
        CheckConstraint("duree_incluse_min >= 0", name="ck_forfait_duree"),
        CheckConstraint("tarif_minute_supp >= 0", name="ck_forfait_tarif"),
    )

    id_forfait: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    libelle: Mapped[str] = mapped_column(String(50), unique=True)
    duree_incluse_min: Mapped[int]
    tarif_minute_supp: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))


# ---------------------------------------------------------------------
# Personnes : héritage « une table par classe » (joined table inheritance)
# ---------------------------------------------------------------------
class PersonneOrm(Base):
    __tablename__ = "personne"
    __table_args__ = (
        CheckConstraint("type_personne IN ('USAGER', 'TECHNICIEN')", name="ck_personne_type"),
    )

    id_personne: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    identifiant: Mapped[str] = mapped_column(String(30), unique=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    type_personne: Mapped[str] = mapped_column(String(20))

    __mapper_args__ = {"polymorphic_on": "type_personne"}


class UsagerOrm(PersonneOrm):
    __tablename__ = "usager"

    id_personne: Mapped[int] = mapped_column(
        ForeignKey("personne.id_personne", ondelete="CASCADE"), primary_key=True
    )
    email: Mapped[str] = mapped_column(String(255), unique=True)
    numero_carte_abonne: Mapped[str | None] = mapped_column(String(30), unique=True)
    id_forfait: Mapped[int] = mapped_column(ForeignKey("forfait.id_forfait"), index=True)

    forfait: Mapped[ForfaitOrm] = relationship()
    courses: Mapped[list[CourseOrm]] = relationship(
        back_populates="usager", order_by="CourseOrm.date_debut"
    )

    __mapper_args__ = {"polymorphic_identity": "USAGER"}


class TechnicienOrm(PersonneOrm):
    __tablename__ = "technicien"

    id_personne: Mapped[int] = mapped_column(
        ForeignKey("personne.id_personne", ondelete="CASCADE"), primary_key=True
    )
    matricule: Mapped[str] = mapped_column(String(20), unique=True)

    signalements: Mapped[list[SignalementOrm]] = relationship(
        back_populates="technicien",
        cascade="all, delete-orphan",
        order_by="SignalementOrm.date_signalement",
    )
    __mapper_args__ = {"polymorphic_identity": "TECHNICIEN"}

# ---------------------------------------------------------------------
# Parc : Station *-- Borne (composition), Borne 0..1 -- 0..1 Velo
# ---------------------------------------------------------------------
class StationOrm(Base):
    __tablename__ = "station"

    id_station: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nom: Mapped[str] = mapped_column(String(100), unique=True)
    adresse: Mapped[str] = mapped_column(String(255))

    bornes: Mapped[list[BorneOrm]] = relationship(
        back_populates="station",
        cascade="all, delete-orphan",
        order_by="BorneOrm.numero",
    )


class BorneOrm(Base):
    __tablename__ = "borne"
    __table_args__ = (
        CheckConstraint("numero >= 1", name="ck_borne_numero"),
        Index("ux_borne_station_numero", "id_station", "numero", unique=True),
    )

    id_borne: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_station: Mapped[int] = mapped_column(
        ForeignKey("station.id_station", ondelete="CASCADE"), index=True
    )
    numero: Mapped[int]
    en_service: Mapped[bool] = mapped_column(default=True)

    station: Mapped[StationOrm] = relationship(back_populates="bornes")
    velo: Mapped[VeloOrm | None] = relationship(back_populates="borne")


class VeloOrm(Base):
    __tablename__ = "velo"
    __table_args__ = (
        CheckConstraint(
            "NOT (etat = 'EN_COURSE' AND id_borne IS NOT NULL)", name="ck_velo_en_course_sans_borne"
        ),
    )

    id_velo: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    numero: Mapped[str] = mapped_column(String(20), unique=True)
    etat: Mapped[EtatVelo] = mapped_column(
        Enum(EtatVelo, native_enum=False, create_constraint=True, length=20, name="ck_velo_etat"),
        default=EtatVelo.DISPONIBLE,
    )
    id_borne: Mapped[int | None] = mapped_column(
        ForeignKey("borne.id_borne", ondelete="SET NULL"), unique=True
    )

    borne: Mapped[BorneOrm | None] = relationship(back_populates="velo")


# ---------------------------------------------------------------------
# Course et Paiement (composition 0..1)
# ---------------------------------------------------------------------
EN_COURS = text("etat = 'DEMARREE'")


class CourseOrm(Base):
    __tablename__ = "course"
    __table_args__ = (
        CheckConstraint("prix >= 0", name="ck_course_prix"),
        CheckConstraint("date_fin IS NULL OR date_fin >= date_debut", name="ck_course_dates"),
        CheckConstraint(
            "(etat = 'DEMARREE') = (date_fin IS NULL AND id_borne_arrivee IS NULL)",
            name="ck_course_cloture",
        ),
        # Règles métier : une seule course en cours par usager et par vélo
        Index("ux_course_en_cours_usager", "id_usager", unique=True,
              sqlite_where=EN_COURS, postgresql_where=EN_COURS),
        Index("ux_course_en_cours_velo", "id_velo", unique=True,
              sqlite_where=EN_COURS, postgresql_where=EN_COURS),
    )

    id_course: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_usager: Mapped[int] = mapped_column(ForeignKey("usager.id_personne"), index=True)
    id_velo: Mapped[int] = mapped_column(ForeignKey("velo.id_velo"), index=True)
    id_borne_depart: Mapped[int] = mapped_column(ForeignKey("borne.id_borne"), index=True)
    id_borne_arrivee: Mapped[int | None] = mapped_column(ForeignKey("borne.id_borne"), index=True)
    date_debut: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    date_fin: Mapped[datetime | None] = mapped_column(DateTime)
    prix: Mapped[float] = mapped_column(Numeric(8, 2, asdecimal=False), default=0)
    etat: Mapped[EtatCourse] = mapped_column(
        Enum(EtatCourse, native_enum=False, create_constraint=True, length=20, name="ck_course_etat"),
        default=EtatCourse.DEMARREE,
    )

    usager: Mapped[UsagerOrm] = relationship(back_populates="courses")
    velo: Mapped[VeloOrm] = relationship()
    borne_depart: Mapped[BorneOrm] = relationship(foreign_keys=[id_borne_depart])
    borne_arrivee: Mapped[BorneOrm | None] = relationship(foreign_keys=[id_borne_arrivee])
    paiement: Mapped[PaiementOrm | None] = relationship(
        back_populates="course", cascade="all, delete-orphan"
    )


class PaiementOrm(Base):
    __tablename__ = "paiement"
    __table_args__ = (CheckConstraint("montant > 0", name="ck_paiement_montant"),)

    id_paiement: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_course: Mapped[int] = mapped_column(
        ForeignKey("course.id_course", ondelete="CASCADE"), unique=True
    )
    montant: Mapped[float] = mapped_column(Numeric(8, 2, asdecimal=False))
    date_paiement: Mapped[datetime | None] = mapped_column(DateTime)
    confirme: Mapped[bool] = mapped_column(default=False)

    course: Mapped[CourseOrm] = relationship(back_populates="paiement")


# ---------------------------------------------------------------------
# Association porteuse d'attribut : Technicien « signale hors service » Velo
# ---------------------------------------------------------------------
class SignalementOrm(Base):
    __tablename__ = "signalement"

    id_signalement: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_technicien: Mapped[int] = mapped_column(ForeignKey("technicien.id_personne"), index=True)
    id_velo: Mapped[int] = mapped_column(ForeignKey("velo.id_velo"), index=True)
    motif: Mapped[str] = mapped_column(String(255))
    date_signalement: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    technicien: Mapped[TechnicienOrm] = relationship(back_populates="signalements")
    velo: Mapped[VeloOrm] = relationship()