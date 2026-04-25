# Validador de Archivos y Extractor de Metadatos

Monolito en FastAPI con arquitectura limpia para analizar archivos binarios sin CRUD tradicional.

## Que hace

- Recibe un archivo por `POST /analyze`.
- Verifica su tipo real con Magic Numbers (no por extension).
- Procesa el analisis en segundo plano (asincrono).
- Permite consultar el resultado por polling en `GET /analyze/{job_id}`.
- Lleva contador acumulado de archivos sospechosos detectados hasta la fecha.
- Incluye frontend HTML simple para subir archivo y ver resultado.

## Tipos soportados

- JPG/JPEG
- PNG
- PDF

## Seguridad (Magic Numbers)

El backend marca un archivo como seguro cuando:

- El MIME real detectado es soportado.
- La extension coincide con el contenido real.

## Metadatos extraidos

### Imagen (JPG/PNG)

- Formato
- Dimensiones
- Modelo de camara (si existe EXIF)
- Si tiene GPS (EXIF)
- Colores predominantes

### PDF

- Numero de paginas
- Autor (si existe)
- Si requiere contrasena
- Version PDF (cuando viene en metadata)

## Arquitectura limpia (monolito)

- `app/domain`: reglas de negocio y analisis puro.
- `app/application`: casos de uso/orquestacion.
- `app/infrastructure`: almacenamiento en memoria de jobs.
- `app/presentation`: endpoints HTTP.
- `main.py`: composicion de la app FastAPI.

Todo vive en un solo despliegue (monolito), pero separado por responsabilidades.

## Ejecucion

1. Instalar dependencias:

```bash
pip install -r requirements.txt
```

2. Levantar servidor:

```bash
uvicorn main:app --reload
```

3. Abrir frontend:

- http://127.0.0.1:8000/

## Endpoints

- `POST /analyze`: inicia analisis y devuelve `job_id`.
- `GET /analyze/{job_id}`: estado y resultado (`processing`, `completed`, `failed`).
- `GET /metrics`: devuelve contador global (`virus_detected_total` y `total_scans`).