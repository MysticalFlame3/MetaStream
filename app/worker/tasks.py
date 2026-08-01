import requests
from celery.exceptions import MaxRetriesExceededError
from app.api.services.meta_graph import fetch_lead
from app.api.db.models import Leads
from app.api.db.session import SessionLocal

@celery_app.task(bind = True, acks_late = True, max_retries = 5, name = "process_meta_lead")
def process_lead_payload(self, payload:dict):
    print(f"celery worker received payload")
    try:
        extracted_leads = []
        for entry in payload.get("entry",[]):
            for change in entry.get("changes",[]):
                leadgen_id = change.get("value",{}).get("leadgen_id")
                if leadgen_id:
                    lead_data = fetch_lead(leadgen_id = str(leadgen_id))
                    extracted_leads.append(lead_data)
        
        if not extracted_leads:
            print("No leads found in payload")
            return True
        return {"status": "success", "data":extracted_leads}

    except requests.exceptions.RequestException as exc:
        retry_delay = 2 ** self.request.retries
        print(f"HTTP fail: Retrying in {retry_delay}s...")
        raise self.retry(exc=exc, countdown=retry_delay)

    except Exception as e:
        print(f"unexpected Error processing lead: {e}")
        return False
        