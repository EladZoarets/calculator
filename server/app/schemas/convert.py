from typing import Literal
from pydantic import BaseModel, Field


class ConvertRequest(BaseModel):
    value: float = Field(..., description="Value to convert")
    from_unit: str = Field(..., description="Source unit identifier")
    to_unit: str = Field(..., description="Target unit identifier")
    category: Literal["rate", "time", "currency"] = Field(
        ..., description="Conversion category"
    )


class ConvertResponse(BaseModel):
    result: float
    factor: float
