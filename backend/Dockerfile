FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python -m spacy download en_core_web_sm || echo "Spacy model will be downloaded on first run"

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
