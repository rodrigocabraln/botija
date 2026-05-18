FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY product_lookup.py api.py image.py ./
COPY strategies ./strategies

EXPOSE 8198

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8198"]
