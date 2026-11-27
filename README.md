# ChronosMem — Memoria Bi-Temporal con Reconciliación Automática

MVP desarrollado para hackathon que resuelve **Stale Memory** (contradicciones por solo hacer `INSERT`) y **Ceguera Temporal** (búsquedas vectoriales que ignoran el paso del tiempo) mediante versionado bi-temporal (`valid_from`, `valid_until`, `ACTIVE` / `SUPERSEDED`), reconciliación con salida estructurada y decaimiento exponencial.

## Arquitectura

- **Backend (`/backend`):** Python + FastAPI + Pydantic v2 + SQLite + `numpy` + Gemini API (`google-genai`).
- **Frontend (`/frontend`):** React + Vite + Tailwind generado en **Lovable** consumiendo la API REST.

### Fórmula de Re-ranking
$$\text{Score} = (0.6 \cdot \text{Similitud\_Coseno}) + (0.3 \cdot e^{-\lambda \cdot \Delta t}) + (0.1 \cdot \text{Importancia})$$

## Arranque Rápido (Backend)

```bash
cd backend
cp .env.example .env
# Agrega tu GEMINI_API_KEY en .env (o usa USE_MOCK_LLM=true para probar sin API key)
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

Documentación interactiva disponible en `http://localhost:8000/docs`.

## Pruebas Automatizadas

```bash
cd backend
uv run pytest
```
