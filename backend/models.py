"""
Modèles de données étanches pour le domaine Utilisateur.
Typage strict via Pydantic v2, contraintes, validateurs, et invariants métier.
Aucun état invalide possible à la frontière.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Literal, NewType, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


# Branded types pour éviter les confusions d'identité
UserId = NewType("UserId", UUID)
Email = NewType("Email", str)


class UserStatus(str, Enum):
    """États possibles d'un utilisateur. Discriminated via enum."""
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    ARCHIVED = "archived"


class UserRole(str, Enum):
    VIEWER = "viewer"
    EDITOR = "editor"
    ADMIN = "admin"


class UserBase(BaseModel):
    """Modèle de base étanche. Config stricte : extra=forbid, frozen où pertinent."""
    model_config = ConfigDict(
        frozen=True,  # Immuable après création pour invariants
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    email: EmailStr
    full_name: Annotated[str, Field(min_length=2, max_length=100)]
    role: UserRole = UserRole.VIEWER


class UserCreate(UserBase):
    """Payload de création. Pas d'ID ni status (géré par le service)."""
    pass


class UserUpdate(BaseModel):
    """Update partiel étanche. Seuls les champs autorisés."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    full_name: Optional[Annotated[str, Field(min_length=2, max_length=100)]] = None
    role: Optional[UserRole] = None


class User(UserBase):
    """Entité complète. ID et timestamps gérés, status avec transitions contrôlées."""
    id: UserId
    status: UserStatus
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="after")
    def enforce_invariants(self) -> "User":
        # Invariant : un ARCHIVED ne peut pas avoir de role autre que VIEWER (exemple métier)
        if self.status == UserStatus.ARCHIVED and self.role != UserRole.VIEWER:
            raise ValueError("Un utilisateur archivé doit avoir le rôle VIEWER")
        return self


class StatusTransition(BaseModel):
    """Commande de transition d'état. Étanchéité des transitions autorisées."""
    model_config = ConfigDict(extra="forbid")

    target_status: UserStatus
    reason: Annotated[str, Field(min_length=5, max_length=500)]


# Règles de transition (pure, testable)
ALLOWED_TRANSITIONS: dict[UserStatus, set[UserStatus]] = {
    UserStatus.PENDING: {UserStatus.ACTIVE, UserStatus.ARCHIVED},
    UserStatus.ACTIVE: {UserStatus.SUSPENDED, UserStatus.ARCHIVED},
    UserStatus.SUSPENDED: {UserStatus.ACTIVE, UserStatus.ARCHIVED},
    UserStatus.ARCHIVED: set(),  # Terminal
}


def can_transition(current: UserStatus, target: UserStatus) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())
