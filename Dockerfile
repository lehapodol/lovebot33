FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# Persist DB/data if you mount ./data to /app/data
ENV PYTHONUNBUFFERED=1
CMD ["python", "run.py"]
