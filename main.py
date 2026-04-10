from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from database import SessionLocal, FileStat
from processor import analyze_file_logic

app = FastAPI()

# Servir archivos estáticos (Frontend)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.post("/analyze")
async def analyze_file(file: UploadFile = File(...)):
    # Leer el archivo en memoria (Binary Stream)
    contents = await file.read()
    size_kb = len(contents) / 1024
    
    # Llamar al "Servicio" de procesamiento
    result = analyze_file_logic(contents, file.filename)
    
    # Guardar en Base de Datos (KPIs)
    db = SessionLocal()
    new_stat = FileStat(
        filename=file.filename,
        file_type=result["detected_mime"],
        size_kb=int(size_kb),
        is_valid=str(result["is_secure"])
    )
    db.add(new_stat)
    db.commit()
    db.close()
    
    return result

@app.get("/stats")
def get_stats():
    db = SessionLocal()
    stats = db.query(FileStat).all()
    db.close()
    return stats