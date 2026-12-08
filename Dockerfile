FROM python:3.11-slim

# Jalankan container dengan UID 1000 sesuai standar keamanan Hugging Face Spaces
RUN useradd -m -u 1000 user
ENV HOME=/home/user \
    PORT=7860

WORKDIR /app

# Pustaka sistem minimal untuk OpenCV dan pemrosesan citra
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY --chown=user:user requirements-deploy.txt .
RUN pip install --no-cache-dir -r requirements-deploy.txt

# Salin kode backend, frontend dist ter-build, dan bobot model SAM terbaik
COPY --chown=user:user server.py ./
COPY --chown=user:user src/ ./src/
COPY --chown=user:user web/dist/ ./web/dist/
COPY --chown=user:user outputs/reports/sam/ensemble_best.json ./outputs/reports/sam/ensemble_best.json
COPY --chown=user:user outputs/models/sam/ ./outputs/models/sam/

RUN mkdir -p /app/outputs/reports && chown -R user:user /app

USER user
EXPOSE 7860

CMD ["python", "server.py"]
