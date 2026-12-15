"""Owner-restricted checklist storage and authenticated model generation."""

from datetime import datetime, timezone
from typing import Annotated
from threading import BoundedSemaphore
from uuid import UUID, uuid4

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints, model_validator
from pymongo import ReturnDocument

from app.auth import current_session

router = APIRouter(prefix="/api/checklists", tags=["checklists"])
generation_slot = BoundedSemaphore(1)
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Instructions = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]
Requirement = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Passage = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class ChecklistItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID = Field(default_factory=uuid4)
    text: Requirement
    source: Passage
    completed: StrictBool = False


class ChecklistContent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    instructions: Instructions
    items: list[ChecklistItem] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def unique_item_ids(self):
        if len({item.id for item in self.items}) != len(self.items):
            raise ValueError("Checklist item IDs must be unique.")
        return self


class ChecklistUpdate(ChecklistContent):
    revision: int = Field(ge=1, strict=True)


class GenerationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    instructions: Instructions


def validate_passages(content: ChecklistContent):
    # PDF copying often changes line breaks. Whitespace may differ, but the
    # words, punctuation, and letter case must still come from the source.
    instructions = " ".join(content.instructions.split())
    if any(" ".join(item.source.split()) not in instructions for item in content.items):
        raise HTTPException(422, "Each supporting passage must come from the instructions.")


def owned_filter(checklist_id: str, context: dict) -> dict:
    if not ObjectId.is_valid(checklist_id):
        raise HTTPException(404, "Checklist not found.")
    return {"_id": ObjectId(checklist_id), "owner_id": context["user"]["_id"]}


def public_checklist(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        **{key: document[key] for key in
           ("title", "instructions", "items", "revision", "created_at", "updated_at")},
        **({"generation": document["generation"]} if "generation" in document else {}),
    }


def store_checklist(content: ChecklistContent, request: Request, context: dict, generation: dict | None = None):
    validate_passages(content)
    now = datetime.now(timezone.utc)
    # MongoDB stores milliseconds; return the same precision on create/reopen.
    now = now.replace(microsecond=(now.microsecond // 1000) * 1000)
    document = {
        **content.model_dump(mode="json"),
        "owner_id": context["user"]["_id"],
        "revision": 1, "created_at": now, "updated_at": now,
    }
    if generation is not None:
        document["generation"] = generation
    document["_id"] = request.app.state.database.checklists.insert_one(document).inserted_id
    return public_checklist(document)


@router.post("/generate", status_code=201)
def generate_checklist(content: GenerationInput, request: Request, context: dict = Depends(current_session)):
    # Import here because the model client reuses this module's validated
    # content schema. There is no second, weaker storage path for AI output.
    from app.model import extract_requirements

    if not generation_slot.acquire(blocking=False):
        raise HTTPException(429, "Another checklist is being prepared. Please try again shortly.")
    try:
        items, metadata = extract_requirements(content.title, content.instructions, request.app.state.settings)
        # Generation can take time: logout, expiry, or deletion while waiting
        # must stop the result from being stored or returned.
        fresh_context = current_session(request)
        return store_checklist(
            ChecklistContent(title=content.title, instructions=content.instructions, items=items),
            request, fresh_context, generation=metadata,
        )
    finally:
        generation_slot.release()


@router.post("", status_code=201)
def create_checklist(content: ChecklistContent, request: Request, context: dict = Depends(current_session)):
    return store_checklist(content, request, context)


@router.get("")
def list_checklists(request: Request, offset: int = Query(default=0, ge=0),
                    context: dict = Depends(current_session)):
    page_size = 20
    documents = list(request.app.state.database.checklists.find(
        {"owner_id": context["user"]["_id"]},
        {"title": 1, "items.completed": 1, "revision": 1, "created_at": 1, "updated_at": 1},
    ).sort([("updated_at", -1), ("_id", -1)]).skip(offset).limit(page_size + 1))
    return {
        "checklists": [{
            "id": str(document["_id"]), "title": document["title"],
            "item_count": len(document["items"]),
            "completed_count": sum(item["completed"] for item in document["items"]),
            "updated_at": document["updated_at"],
        } for document in documents[:page_size]],
        "next_offset": offset + page_size if len(documents) > page_size else None,
    }


@router.get("/{checklist_id}")
def get_checklist(checklist_id: str, request: Request, context: dict = Depends(current_session)):
    document = request.app.state.database.checklists.find_one(owned_filter(checklist_id, context))
    if document is None:
        raise HTTPException(404, "Checklist not found.")
    return public_checklist(document)


@router.put("/{checklist_id}")
def update_checklist(checklist_id: str, content: ChecklistUpdate, request: Request,
                     context: dict = Depends(current_session)):
    query = owned_filter(checklist_id, context)
    validate_passages(content)
    collection = request.app.state.database.checklists
    document = collection.find_one_and_update(
        {**query, "revision": content.revision},
        {"$set": {**content.model_dump(mode="json", exclude={"revision"}),
                  "updated_at": datetime.now(timezone.utc)}, "$inc": {"revision": 1}},
        return_document=ReturnDocument.AFTER,
    )
    if document is None:
        if collection.find_one(query, {"_id": 1}) is None:
            raise HTTPException(404, "Checklist not found.")
        raise HTTPException(409, "This checklist changed in another tab. Reload it before saving.")
    return public_checklist(document)


@router.delete("/{checklist_id}", status_code=204)
def delete_checklist(checklist_id: str, request: Request, context: dict = Depends(current_session)):
    result = request.app.state.database.checklists.delete_one(owned_filter(checklist_id, context))
    if not result.deleted_count:
        raise HTTPException(404, "Checklist not found.")
