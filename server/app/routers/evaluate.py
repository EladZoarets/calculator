from fastapi import APIRouter
from app.schemas.evaluate import EvaluateRequest, EvaluateResponse
from app.services.evaluator import evaluate as evaluate_expression

router = APIRouter()


@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate_endpoint(request: EvaluateRequest) -> EvaluateResponse:
    """
    Evaluate a mathematical or financial expression server-side.
    Always returns HTTP 200 — math errors are surfaced in response.error,
    not as HTTP error codes, so the frontend can distinguish domain errors
    from network/server failures.
    """
    result = evaluate_expression(
        request.expression,
        variables=request.variables or None,
    )
    return EvaluateResponse(**result)
