# The A2UI chat (chat/app.py) and the solution agent in one Cloud Run service.
#   gcloud run deploy generative-ui --source lecture6/03_generative_ui ...
FROM python:3.12-slim

WORKDIR /app/lecture6/03_generative_ui
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY chat ./chat
COPY solution ./solution

# Cloud Run cannot reach FH Lion (private network), so default to Gemini.
ENV USE_LOCAL_LLM=false
# Cloud Run sets $PORT; uvicorn must listen on all interfaces.
CMD exec uvicorn chat.app:app --host 0.0.0.0 --port ${PORT:-8080}
