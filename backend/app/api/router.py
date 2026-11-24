from fastapi import APIRouter

from app.api.v1 import health

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])

from app.modules.auth.routes import router as auth_router

api_router.include_router(auth_router)

from app.modules.clinical.routes import router as clinical_router
from app.modules.laboratory.routes import router as laboratory_router
from app.modules.patients.routes import router as patients_router
from app.modules.studies.routes import router as studies_router

for router in (patients_router, studies_router, clinical_router, laboratory_router):
    api_router.include_router(router)

from app.modules.imaging.routes import router as imaging_router

api_router.include_router(imaging_router)

from app.modules.laboratory.documents import router as documents_router

api_router.include_router(documents_router)

from app.modules.ai_results.routes import router as ai_router
from app.modules.hermes.demo_routes import router as hermes_demo_router
from app.modules.hermes.routes import router as hermes_router
from app.modules.hermes.workup_routes import router as hermes_workup_router

api_router.include_router(ai_router)
api_router.include_router(hermes_router)
api_router.include_router(hermes_demo_router)
api_router.include_router(hermes_workup_router)

from app.modules.doctor_review.routes import router as review_router
from app.modules.reports.routes import router as reports_router

api_router.include_router(review_router)
api_router.include_router(reports_router)

from app.modules.admin.routes import router as admin_router
from app.modules.hospital.care_routes import router as hospital_care_router
from app.modules.hospital.routes import router as hospital_router
from app.modules.public_content.routes import router as public_content_router

api_router.include_router(admin_router)
api_router.include_router(hospital_router)
api_router.include_router(hospital_care_router)
api_router.include_router(public_content_router)
