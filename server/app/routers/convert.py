from fastapi import APIRouter
from app.schemas.convert import ConvertRequest, ConvertResponse
from app.services.converter import convert as convert_units

router = APIRouter()


@router.post("/convert", response_model=ConvertResponse)
async def convert_endpoint(request: ConvertRequest) -> ConvertResponse:
    """
    Convert a value between financial units.
    Returns HTTP 422 for unknown units or incompatible categories.
    """
    result = convert_units(
        value=request.value,
        from_unit=request.from_unit,
        to_unit=request.to_unit,
        category=request.category,
    )
    return ConvertResponse(**result)
