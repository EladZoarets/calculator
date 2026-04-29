import re
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator

# Valid Python identifier: starts with letter or underscore, followed by up to
# 63 alphanumeric/underscore characters (total max 64 chars).
IDENTIFIER_RE = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]{0,63}$')

# Combined upper bound on expression + all variable assignment text.
_MAX_COMBINED_LENGTH = 2000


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

    @field_validator("variables")
    @classmethod
    def validate_variable_keys(cls, v: dict[str, float]) -> dict[str, float]:
        """Reject any key that is not a safe Python identifier."""
        for key in v:
            if not IDENTIFIER_RE.match(key):
                raise ValueError(
                    f"Invalid variable name '{key}': must be a valid identifier "
                    "(letters, digits, underscore, max 64 chars)"
                )
            if key.startswith("__"):
                raise ValueError(f"Variable name '{key}' is reserved")
        return v

    @model_validator(mode="after")
    def check_combined_length(self) -> "EvaluateRequest":
        """Guard against payloads that explode in combined size."""
        # Measure total text that would reach the evaluator
        var_text = "; ".join(f"{k} = {v}" for k, v in self.variables.items())
        combined = len(self.expression) + (len(var_text) + 2 if var_text else 0)
        if combined > _MAX_COMBINED_LENGTH:
            raise ValueError(
                f"Combined length of expression and variable assignments "
                f"({combined}) exceeds the maximum allowed ({_MAX_COMBINED_LENGTH})"
            )
        return self


class EvaluateResponse(BaseModel):
    result: Optional[float] = None
    error: Optional[str] = None
    parsed: Optional[str] = None
