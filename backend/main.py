"""
API FastAPI minimale exposant la brique UserService.
Typage strict des schémas, pas de logique métier dans les routes.
"""
from typing import List
from uuid import UUID

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse

from models import User, UserCreate, UserId, UserUpdate, StatusTransition
from service import UserService

app = FastAPI(
    title="Senior Architecture Rigor Demo - User Service",
    description="Brique fonctionnelle isolée avec modèles étanches et règles métier strictes.",
    version="1.0.0",
)

service = UserService()


@app.post("/users", response_model=User, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate) -> User:
    return service.create(payload)


@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: UUID) -> User:
    user = service.get(UserId(user_id))
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    return user


@app.get("/users", response_model=List[User])
def list_users() -> List[User]:
    return service.list_all()


@app.patch("/users/{user_id}", response_model=User)
def update_user(user_id: UUID, payload: UserUpdate) -> User:
    updated = service.update(UserId(user_id), payload)
    if not updated:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    return updated


@app.post("/users/{user_id}/transition", response_model=User)
def transition_user(user_id: UUID, transition: StatusTransition) -> User:
    try:
        updated = service.transition_status(UserId(user_id), transition)
        if not updated:
            raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
        return updated
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: UUID) -> None:
    if not service.delete(UserId(user_id)):
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
