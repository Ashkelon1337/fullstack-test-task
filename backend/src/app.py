# в download_file сделал почанковую загрузку


from fastapi import FastAPI, HTTPException, Depends
from fastapi import File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status
from src.schemas import AlertItem, FileItem, FileUpdate
from src.service import create_file, delete_file, get_file, list_alerts, list_files, update_file, STORAGE_DIR
from src.tasks import scan_file_for_threats
from src.database import get_db
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/files", response_model=list[FileItem])
async def list_files_view(session: AsyncSession = Depends(get_db)):
    return await list_files(session)


@app.get("/alerts", response_model=list[AlertItem])
async def list_alerts_view(session: AsyncSession = Depends(get_db)):
    return await list_alerts(session)


@app.post("/files", response_model=FileItem, status_code=201)
async def create_file_view(
    title: str = Form(...),
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db)
):
    file_item = await create_file(title=title, upload_file=file, session=session)
    scan_file_for_threats.delay(file_item.id)
    return file_item


@app.get("/files/{file_id}", response_model=FileItem)
async def get_file_view(file_id: str, session: AsyncSession = Depends(get_db)):
    return await get_file(file_id, session)


@app.patch("/files/{file_id}", response_model=FileItem)
async def update_file_view(
    file_id: str,
    payload: FileUpdate,
    session: AsyncSession = Depends(get_db)
):
    return await update_file(file_id=file_id, title=payload.title, session=session)


@app.get("/files/{file_id}/download")
async def download_file(file_id: str, session: AsyncSession = Depends(get_db)):
    file_item = await get_file(file_id, session)
    stored_path = STORAGE_DIR / file_item.stored_name
    CHUNK_SIZE = 1024 * 1024
    if not stored_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    def iter_file():
        with open(stored_path, mode="rb") as file_like:
            while chunk := file_like.read(CHUNK_SIZE):
                yield chunk
    return StreamingResponse(
        iter_file(),
        media_type=file_item.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{file_item.original_name}"'}
    )


@app.delete("/files/{file_id}", status_code=204)
async def delete_file_view(file_id: str, session: AsyncSession = Depends(get_db)):
    await delete_file(file_id, session)
