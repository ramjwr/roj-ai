
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from api.auth import get_current_user
from database.feedback import save_feedback

router = APIRouter()


class FeedbackRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    answer: str = Field(min_length=1, max_length=10000)
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=2000)


@router.post("/feedback")
def feedback(
    data: FeedbackRequest,
    user=Depends(get_current_user)
):
    feedback_id = save_feedback(
        question=data.question,
        answer=data.answer,
        rating=data.rating,
        comment=data.comment
    )

    return {
        "success": True,
        "feedback_id": feedback_id
    }
