# Senior Architecture Rigor Demo

**Objectif :** Écraser le code jetable des « vibe coders » par une rigueur architecturale senior.

## Brique fonctionnelle isolée

### Backend (Python / FastAPI / Pydantic)
- Modèles étanches (`frozen`, `extra=forbid`, validateurs, invariants métier)
- Branded types (`UserId = NewType(...)`)
- Transitions d'état contrôlées (machine à états pure)
- Service métier isolé, testable sans FastAPI
- Routes fines : uniquement orchestration

### Frontend (TypeScript / React / Tailwind)
- Composant `UserProfile` avec typage strict (aucune `any`)
- États discriminés (`LoadingState`)
- Contrats alignés sur les modèles backend
- Styles uniquement via Tailwind

## Tests
```bash
cd backend
python -m pytest test_service.py -v
# 11 passed
```

## Lancer l'API
```bash
cd backend
uvicorn main:app --reload
```

## Choix techniques seniors
- **Invariants au niveau du type** : impossible de créer un état invalide
- **Immutabilité** : `frozen=True` + reconstruction
- **Séparation stricte** : modèles / service / routes
- **Tests avant commit** : 100 % de succès obligatoire
- **Pas de magie** : règles de transition explicites et testées

Ce dépôt est une démonstration de ce qu'un senior livre en 4 heures : du code que l'on peut maintenir, étendre et faire confiance.
