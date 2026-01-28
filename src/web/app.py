from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import json
import os
import pandas as pd
import io
from fastapi.responses import StreamingResponse

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="src/web/static"), name="static")

@app.get("/")
async def read_root():
    return FileResponse('src/web/static/index.html')

@app.get("/api/etfs")
async def get_etfs():
    # Read data from the root directory
    file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "etf_data.json")
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    return []

@app.get("/api/export")
async def export_etfs():
    file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "etf_data.json")
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        df = pd.DataFrame(data)
        
        # Create Excel file in memory
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='ETFs')
        
        output.seek(0)
        
        headers = {
            'Content-Disposition': 'attachment; filename="etf_data.xlsx"'
        }
        
        return StreamingResponse(output, headers=headers, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    return {"error": "No data found"}
