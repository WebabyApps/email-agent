from fastapi import APIRouter

from app.api.routes import actions, auth, business, emails, health, labels, mail_accounts, watch


api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(mail_accounts.router, prefix="/mail-accounts", tags=["mail accounts"])
api_router.include_router(emails.router, prefix="/emails", tags=["emails"])
api_router.include_router(labels.router, prefix="/labels", tags=["labels"])
api_router.include_router(watch.router, prefix="/watch", tags=["watch"])
api_router.include_router(business.router, tags=["business"])
api_router.include_router(actions.router, prefix="/actions", tags=["human in the loop"])
