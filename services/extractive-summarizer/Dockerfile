# Use Python as the base image
FROM python:3.11-slim


WORKDIR /app

RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    && rm -rf /var/lib/apt/lists/*


COPY requirements.txt .

RUN pip install --upgrade pip \
    && pip install --default-timeout=100 --no-cache-dir -r requirements.txt



RUN python -c "from sentence_transformers import SentenceTransformer; \
    SentenceTransformer('BAAI/bge-base-en')" \
 && python -c "from sentence_transformers import SentenceTransformer; \
    SentenceTransformer('sentence-transformers/all-mpnet-base-v2')" \
 && python -c "from transformers import BartTokenizer, BartForConditionalGeneration; \
    BartTokenizer.from_pretrained('facebook/bart-large-cnn'); \
    BartForConditionalGeneration.from_pretrained('facebook/bart-large-cnn')"
COPY . .

ENV PYTHONPATH=/app/src



EXPOSE 8080

# Run the app with Uvicorn
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8080"]
