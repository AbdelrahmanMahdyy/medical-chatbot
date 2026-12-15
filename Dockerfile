# Single-container image: FastAPI serves the API and the prebuilt React UI (app/static).
# Used for Hugging Face Spaces (Docker SDK), which expects port 7860 and a non-root user (uid 1000).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN useradd -m -u 1000 user
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=user app ./app
COPY --chown=user data ./data

USER user
EXPOSE 7860

# GEMINI_API_KEY is supplied at runtime (a Space secret), never baked into the image.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
