"""
Luminesce Genesis Web API.

Project discovery, validation, preview, and administrator-authorized
knowledge import through the local RAG service.
"""

import json
import os
import secrets
import urllib.error
import urllib.request

from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field


router = APIRouter(
    prefix="/api/genesis",
    tags=["Genesis"],
)

GENESIS_DIR = Path(__file__).resolve().parents[4] / "genesis"

RAG_KNOWLEDGE_URL = "http://127.0.0.1:8001/knowledge"


# ------------------------------------------------------------
# Administrator authorization
# ------------------------------------------------------------

def require_genesis_admin(
    x_genesis_admin_key: str | None = Header(default=None),
):
    """Require administrator authorization for Genesis imports."""

    expected_key = os.environ.get("LUMIN_GENESIS_ADMIN_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Genesis administration is not configured",
        )

    if not x_genesis_admin_key or not secrets.compare_digest(
        x_genesis_admin_key,
        expected_key,
    ):
        raise HTTPException(
            status_code=403,
            detail="Genesis administrator authorization required",
        )


# ------------------------------------------------------------
# Project discovery
# ------------------------------------------------------------

@router.get("/projects")
def list_genesis_projects():
    """List available Genesis configuration files."""

    if not GENESIS_DIR.is_dir():
        return {"projects": []}

    projects = sorted(
        path.stem
        for path in GENESIS_DIR.glob("*.json")
        if path.is_file()
    )

    return {"projects": projects}


# ------------------------------------------------------------
# Project validation and preview
# ------------------------------------------------------------

@router.get("/preview/{project}")
def preview_project(project: str):
    """Read and validate a Genesis project."""

    if not project or not all(
        char.isascii() and (char.isalnum() or char in "_-")
        for char in project
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid project name",
        )

    file_path = GENESIS_DIR / f"{project}.json"

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Genesis project not found",
        )

    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        required = (
            "project",
            "assistant_name",
            "business_name",
            "industry",
            "purpose",
            "knowledge",
        )

        for field in required:
            if field not in data:
                raise ValueError(
                    f"Missing required field: {field}"
                )

        if data["project"] != project:
            raise ValueError("Project identifier mismatch")

        if not isinstance(data["knowledge"], list):
            raise ValueError("Knowledge must be a list")

        for number, record in enumerate(
            data["knowledge"],
            start=1,
        ):
            if not isinstance(record, dict):
                raise ValueError(
                    f"Record {number} must be an object"
                )

            for field in ("content", "source_type", "source"):
                if field not in record:
                    raise ValueError(
                        f"Record {number} missing required field: {field}"
                    )

                if not isinstance(record[field], str):
                    raise ValueError(
                        f"Record {number} field '{field}' must be text"
                    )

            if not record["content"].strip():
                raise ValueError(
                    f"Record {number} content cannot be empty"
                )

        return {
            "valid": True,
            "project": data["project"],
            "assistant_name": data["assistant_name"],
            "business_name": data["business_name"],
            "industry": data["industry"],
            "purpose": data["purpose"],
            "knowledge_count": len(data["knowledge"]),
            "knowledge": data["knowledge"],
        }

    except (ValueError, UnicodeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# ------------------------------------------------------------
# Import request
# ------------------------------------------------------------

class GenesisImportRequest(BaseModel):
    project: str = Field(min_length=1)
    confirmation: str = Field(min_length=1)


# ------------------------------------------------------------
# RAG ingestion
# ------------------------------------------------------------

def send_knowledge_to_rag(project: str, record: dict):
    """Send one Genesis knowledge record to local RAG."""

    payload = {
        "project": project,
        "content": record["content"],
        "source_type": record["source_type"],
        "source": record["source"],
    }

    request = urllib.request.Request(
        RAG_KNOWLEDGE_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
        },
        method="POST",
    )

    # Bypass proxy configuration for the local service.
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    with opener.open(request, timeout=60) as response:
        result = json.load(response)

    if (
        result.get("status") != "stored"
        or not result.get("id")
        or result.get("project") != project
    ):
        raise ValueError(
            "RAG returned an unexpected ingestion response"
        )

    return result


# ------------------------------------------------------------
# Administrator-authorized Genesis import
# ------------------------------------------------------------

@router.post(
    "/import",
    dependencies=[Depends(require_genesis_admin)],
)
def import_genesis_project(req: GenesisImportRequest):
    """Validate and import Genesis knowledge into local RAG."""

    if req.confirmation != req.project:
        raise HTTPException(
            status_code=400,
            detail="Project confirmation does not match",
        )

    package = preview_project(req.project)

    records = package["knowledge"]

    imported_ids = []

    for number, record in enumerate(records, start=1):

        try:
            result = send_knowledge_to_rag(
                req.project,
                record,
            )

            imported_ids.append(result["id"])

        except (
            urllib.error.URLError,
            ValueError,
            TimeoutError,
            OSError,
        ) as error:

            raise HTTPException(
                status_code=502,
                detail={
                    "message": "Genesis import interrupted",
                    "project": req.project,
                    "failed_record": number,
                    "confirmed_records": len(imported_ids),
                    "confirmed_ids": imported_ids,
                    "total_records": len(records),
                    "error": str(error),
                },
            )

    return {
        "success": True,
        "project": req.project,
        "validated": True,
        "knowledge_count": len(records),
        "confirmed_records": len(imported_ids),
        "record_ids": imported_ids,
        "message": "Genesis import complete",
    }
