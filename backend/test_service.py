"""
Tests unitaires minimaux mais exhaustifs de la logique métier.
Couverture des chemins heureux, erreurs, invariants, transitions interdites.
Objectif : 100 % de succès avant tout commit.
"""
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from models import (
    UserCreate,
    UserRole,
    UserStatus,
    UserUpdate,
    StatusTransition,
    can_transition,
    User,
    UserId,
)
from service import UserService


@pytest.fixture
def service() -> UserService:
    return UserService()


@pytest.fixture
def sample_create() -> UserCreate:
    return UserCreate(
        email="alice@example.com",
        full_name="Alice Martin",
        role=UserRole.EDITOR,
    )


def test_create_user_sets_pending_and_invariants(service: UserService, sample_create: UserCreate):
    user = service.create(sample_create)
    assert user.status == UserStatus.PENDING
    assert user.email == sample_create.email
    assert user.role == UserRole.EDITOR
    assert user.full_name == "Alice Martin"
    assert isinstance(user.id, UUID)  # NewType est purement un construct de typage
    assert user.created_at.tzinfo is not None


def test_get_and_list(service: UserService, sample_create: UserCreate):
    created = service.create(sample_create)
    fetched = service.get(created.id)
    assert fetched == created
    assert len(service.list_all()) == 1


def test_update_partial(service: UserService, sample_create: UserCreate):
    user = service.create(sample_create)
    updated = service.update(
        user.id, UserUpdate(full_name="Alice Updated", role=UserRole.ADMIN)
    )
    assert updated is not None
    assert updated.full_name == "Alice Updated"
    assert updated.role == UserRole.ADMIN
    assert updated.email == user.email
    assert updated.updated_at > user.updated_at


def test_update_nonexistent_returns_none(service: UserService):
    fake_id = UserId(uuid4())
    assert service.update(fake_id, UserUpdate(full_name="XX")) is None


def test_valid_transition_pending_to_active(service: UserService, sample_create: UserCreate):
    user = service.create(sample_create)
    transition = StatusTransition(target_status=UserStatus.ACTIVE, reason="Validation manuelle OK")
    updated = service.transition_status(user.id, transition)
    assert updated is not None
    assert updated.status == UserStatus.ACTIVE


def test_invalid_transition_raises(service: UserService, sample_create: UserCreate):
    user = service.create(sample_create)
    # PENDING ne peut pas aller directement à SUSPENDED
    transition = StatusTransition(target_status=UserStatus.SUSPENDED, reason="Tentative illégale")
    with pytest.raises(ValueError, match="Transition interdite"):
        service.transition_status(user.id, transition)


def test_archived_is_terminal(service: UserService, sample_create: UserCreate):
    user = service.create(sample_create)
    # Force archive
    service.transition_status(
        user.id, StatusTransition(target_status=UserStatus.ARCHIVED, reason="Archive forcée")
    )
    with pytest.raises(ValueError):
        service.transition_status(
            user.id, StatusTransition(target_status=UserStatus.ACTIVE, reason="Impossible")
        )


def test_invariant_archived_must_be_viewer():
    """Le modèle refuse un archivé avec role non VIEWER."""
    with pytest.raises(ValueError, match="rôle VIEWER"):
        User(
            id=UserId(uuid4()),
            email="bob@example.com",
            full_name="Bob",
            role=UserRole.ADMIN,
            status=UserStatus.ARCHIVED,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )


def test_can_transition_pure():
    assert can_transition(UserStatus.PENDING, UserStatus.ACTIVE)
    assert not can_transition(UserStatus.ARCHIVED, UserStatus.ACTIVE)
    assert not can_transition(UserStatus.PENDING, UserStatus.SUSPENDED)


def test_delete_soft_archives_when_possible(service: UserService, sample_create: UserCreate):
    user = service.create(sample_create)
    assert service.delete(user.id) is True
    archived = service.get(user.id)
    assert archived is not None
    assert archived.status == UserStatus.ARCHIVED


def test_delete_hard_when_already_archived(service: UserService, sample_create: UserCreate):
    user = service.create(sample_create)
    service.transition_status(
        user.id, StatusTransition(target_status=UserStatus.ARCHIVED, reason="Archive")
    )
    assert service.delete(user.id) is True
    assert service.get(user.id) is None
