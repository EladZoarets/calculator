from typing import Optional
from pydantic import BaseModel, Field, field_validator


class EvaluateRequest(BaseModel):
    expression: str = Field(
        ...,
        max_length=1000,
        min_length=1,
        description="Mathematical or financial expression to evaluate",
    )
    variables: dict[str, float] = Field(
        default_factory=dict,
        description="Named variable bindings passed into the evaluator",
    )

    @field_validator("expression", mode="before")
    @classmethod
    def strip_and_require_non_empty(cls, v: str) -> str:
        """Strip surrounding whitespace then enforce min_length=1."""
        stripped = v.strip()
        if not stripped:
            raise ValueError("expression must not be empty or whitespace-only")
        return stripped


class EvaluateResponse(BaseModel):
    result: Optional[float] = None
    error: Optional[str] = None
    parsed: Optional[str] = None
