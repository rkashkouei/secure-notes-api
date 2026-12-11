"""Request and response shapes. Pydantic validates input automatically (-> 422)."""

from pydantic import BaseModel, ConfigDict, Field


class NoteIn(BaseModel):
    """Body for creating (POST) and updating (PUT) a note."""

    # Strip spaces, so a title of "   " becomes "" and fails min_length.
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=10_000)


class NoteOut(BaseModel):
    """What the API returns. owner_id is deliberately not exposed."""

    id: int
    title: str
    content: str
    created_at: str
    updated_at: str
