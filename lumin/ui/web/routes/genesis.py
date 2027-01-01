"""
Genesis Web API
Initial read-only Genesis integration.
"""

import json
from pathlib import Path

import os
import secrets

from fastapi import APIRouter, HTTPException, Depends
from fastapi import Header

router = APIRouter(prefix="/api/genesis", tags=["Genesis"])

def require_genesis_admin(
    x_genesis_admin_key: str | None = Header(default=None),
):
    """Require an administrator key for Genesis writes."""

    expected_key = os.environ.get("LUMIN_GENESIS_ADMIN_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Genesis administration is not configured"
        )

    if not x_genesis_admin_key or not secrets.compare_digest(
        x_genesis_admin_key,
        expected_key
    ):
        raise HTTPException(
            status_code=403,
            detail="Genesis administrator authorization required"
        )

GENESIS_DIR = Path(__file__).resolve().parents[4] / "genesis"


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


@router.get("/preview/{project}")
def preview_project(project: str):
    """Read and validate a Genesis project."""

    if not project or not all(
        char.isalnum() or char in "_-"
        for char in project
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid project name"
        )

    file_path = GENESIS_DIR / f"{project}.json"

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Genesis project not found"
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
                raise ValueError(f"Missing required field: {field}")

        if data["project"] != project:
            raise ValueError("Project identifier mismatch")

        if not isinstance(data["knowledge"], list):
            raise ValueError("Knowledge must be a list")

        for number, record in enumerate(data["knowledge"], start=1):
            if not isinstance(record, dict):
                raise ValueError(f"Record {number} must be an object")

            for field in ("content", "source_type", "source"):
                if field not in record:
                    raise ValueError(
                        f"Record {number} missing required field: {field}"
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

    except (ValueError, json.JSONDecodeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


from pydantic import BaseModel, Field


class GenesisImportRequest(BaseModel):
    project: str = Field(min_length=1)
    confirmation: str = Field(min_length=1)


@router.post(
    "/import",
    dependencies=[Depends(require_genesis_admin)]
)


def import_genesis_project(req: GenesisImportRequest):

    if req.confirmation != req.project:
        raise HTTPException(
            status_code=400,
            detail="Project confirmation does not match"
        )


    # Reuse the existing Genesis preview validation.
    package = preview_project(req.project)

    # Database import remains disabled until validation is tested.
    return {
        "success": False,
        "project": req.project,
        "validated": True,
        "knowledge_count": package["knowledge_count"],
        "message": "Genesis validated. Import not yet enabled."
    }
