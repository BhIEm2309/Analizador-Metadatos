FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias de sistema necesarias para magic y pdf
RUN apt-get update && apt-get install -y \
    libmagic1 \
    libpoppler-cpp-dev \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements para Linux/Docker
COPY requirements.docker.txt .

# Instalar dependencias Python
RUN pip install --no-cache-dir -r requirements.docker.txt

# Copiar el código de la aplicación
COPY . .

# Exponer puerto
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/docs').read()" || exit 1

# Ejecutar la aplicación
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
