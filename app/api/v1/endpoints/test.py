from fastapi import APIRouter

router = APIRouter()

@router.get("/test")
def test_endpoint():
    """Simple test endpoint to verify webhook is reachable"""
    return {
        "status": "ok",
        "message": "Vapi webhook endpoint is reachable",
        "endpoints": {
            "webhook": "/api/v1/vapi-webhook",
            "test": "/api/v1/test"
        }
    }
