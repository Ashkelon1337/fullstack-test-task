# загрузка файлов чанками по 1 МБ вместо чтения всего файла в ram.

import mimetypes

from uuid import uuid4
from pathlib import Path
from src.database import STORAGE_DIR

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Alert, StoredFile


async def list_files(session: AsyncSession) -> list[StoredFile]:

    result = await session.execute(select(StoredFile).order_by(StoredFile.created_at.desc()))
    return list(result.scalars().all())


async def list_alerts(session: AsyncSession) -> list[Alert]:
    result = await session.execute(select(Alert).order_by(Alert.created_at.desc()))
    return list(result.scalars().all())


async def get_file(file_id: str, session: AsyncSession) -> StoredFile:

    file_item = await session.get(StoredFile, file_id)
    if not file_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return file_item


async def create_file(title: str, upload_file: UploadFile, session: AsyncSession) -> StoredFile:
    # content = await upload_file.read()
    # if not content:
    #     raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

    file_id = str(uuid4())
    suffix = Path(upload_file.filename or "").suffix
    stored_name = f"{file_id}{suffix}"
    stored_path = STORAGE_DIR / stored_name
    file_size = 0
    try:
        with open(stored_path, "wb") as buffer:
            while chunk := await upload_file.read(1024 * 1024):  # по 1мб
                buffer.write(chunk)
                file_size += len(chunk)
    except Exception:
        if stored_path.exists():
            stored_path.unlink()
        raise HTTPException(status_code=500, detail="Error saving file")
    if file_size == 0:
        if stored_path.exists(): stored_path.unlink()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

    file_item = StoredFile(
        id=file_id,
        title=title,
        original_name=upload_file.filename or stored_name,
        stored_name=stored_name,
        mime_type=upload_file.content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream",
#       size=len(content),
        size=file_size,
        processing_status="uploaded",
    )

    session.add(file_item)
    await session.commit()
    await session.refresh(file_item)
    return file_item


async def update_file(file_id: str, title: str, session: AsyncSession) -> StoredFile:
    file_item = await session.get(StoredFile, file_id)
    if not file_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    file_item.title = title
    await session.commit()
    await session.refresh(file_item)
    return file_item


async def delete_file(file_id: str, session: AsyncSession) -> None:

    file_item = await session.get(StoredFile, file_id)
    if not file_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    stored_path = STORAGE_DIR / file_item.stored_name
    if stored_path.exists():
        stored_path.unlink()
    await session.delete(file_item)
    await session.commit()


async def get_file_path(file_id: str, session: AsyncSession) -> tuple[StoredFile, Path]:
    file_item = await get_file(file_id, session)
    stored_path = STORAGE_DIR / file_item.stored_name
    if not stored_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    return file_item, stored_path


async def create_alert(file_id: str, level: str, message: str, session: AsyncSession) -> Alert:
    alert = Alert(file_id=file_id, level=level, message=message)
    session.add(alert)
    await session.commit()
    await session.refresh(alert)
    return alert
