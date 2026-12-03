from fastapi import APIRouter, Request

from routes.common import get_current_user, templates
from services.prediction_service import get_metadata

router = APIRouter()


@router.get("/", name="home")
def home(request: Request):
    metadata = get_metadata()
    return templates.TemplateResponse(
        request,
        "home.html",
        context={
            "active_page": "home",
            "current_user": get_current_user(request),
            "metadata": metadata,
            "metrics": metadata.get("evaluation", {}),
        },
    )


@router.get("/contact", name="contact")
def contact_page(request: Request):
    return templates.TemplateResponse(
        request,
        "contact.html",
        context={
            "active_page": "contact",
            "current_user": get_current_user(request),
        },
    )
