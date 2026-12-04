"""
Service métier isolé pour la gestion des utilisateurs.
Logique pure, dépendances injectables (ici in-memory pour la démo).
Respect strict des invariants et transitions.
"""
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import uuid4

from models import (
    User,
    UserCreate,
    UserId,
    UserStatus,
    UserRole,
    UserUpdate,
    StatusTransition,
    can_transition,
    Email,
)


class UserService:
    """Brique fonctionnelle isolée : CRUD + transitions d'état avec règles métier."""

    def __init__(self) -> None:
        self._store: Dict[UserId, User] = {}

    def create(self, payload: UserCreate) -> User:
        user_id = UserId(uuid4())
        now = datetime.now(timezone.utc)
        user = User(
            id=user_id,
            email=payload.email,
            full_name=payload.full_name,
            role=payload.role,
            status=UserStatus.PENDING,
            created_at=now,
            updated_at=now,
        )
        self._store[user_id] = user
        return user

    def get(self, user_id: UserId) -> Optional[User]:
        return self._store.get(user_id)

    def list_all(self) -> List[User]:
        return list(self._store.values())

    def update(self, user_id: UserId, payload: UserUpdate) -> Optional[User]:
        existing = self._store.get(user_id)
        if not existing:
            return None

        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            return existing

        # Reconstruction immuable
        data = existing.model_dump()
        data.update(updates)
        data["updated_at"] = datetime.now(timezone.utc)
        updated = User.model_validate(data)
        self._store[user_id] = updated
        return updated

    def transition_status(
        self, user_id: UserId, transition: StatusTransition
    ) -> Optional[User]:
        existing = self._store.get(user_id)
        if not existing:
            return None

        if not can_transition(existing.status, transition.target_status):
            raise ValueError(
                f"Transition interdite : {existing.status.value} → {transition.target_status.value}"
            )

        data = existing.model_dump()
        data["status"] = transition.target_status
        data["updated_at"] = datetime.now(timezone.utc)
        # Forcer l'invariant métier si archivage
        if transition.target_status == UserStatus.ARCHIVED:
            data["role"] = UserRole.VIEWER
        # L'invariant du modèle sera revalidé
        updated = User.model_validate(data)
        self._store[user_id] = updated
        return updated

    def delete(self, user_id: UserId) -> bool:
        """Soft delete via transition vers ARCHIVED si possible, sinon hard pour démo."""
        existing = self._store.get(user_id)
        if not existing:
            return False
        if can_transition(existing.status, UserStatus.ARCHIVED):
            self.transition_status(
                user_id, StatusTransition(target_status=UserStatus.ARCHIVED, reason="Suppression demandée")
            )
            return True
        # Déjà archivé ou impossible : hard delete pour la démo
        del self._store[user_id]
        return True
