from datetime import datetime
from backend.app.database import SessionLocal
from backend.app.models import Child, HealthRecord, GrowthMetric

def get_child_context_summary(child_id: str) -> str:
    """
    Builds a comprehensive profile and historical text summary of the child 
    to enrich the AI agent's reasoning context.
    """
    db = SessionLocal()
    try:
        child = db.query(Child).filter(Child.id == child_id).first()
        if not child:
            return "No child profile found."

        dob = child.date_of_birth
        today = datetime.utcnow().date()
        age_months = (today.year - dob.year) * 12 + today.month - dob.month
        
        summary = (
            f"=== ACTIVE CHILD PROFILE ===\n"
            f"Name: {child.name}\n"
            f"Age: {age_months} months (DOB: {dob})\n"
            f"Gender: {child.gender or 'Not Specified'}\n"
            f"Allergy Profile: {child.allergy_profile or 'None'}\n"
        )

        # Retrieve 3 most recent growth logs
        growth_logs = (
            db.query(GrowthMetric)
            .filter(GrowthMetric.child_id == child_id)
            .order_by(GrowthMetric.recorded_date.desc())
            .limit(3)
            .all()
        )
        if growth_logs:
            summary += "\n--- Growth Milestone History ---\n"
            for log in growth_logs:
                summary += f"- Date: {log.recorded_date}, Height: {log.height_cm}cm, Weight: {log.weight_kg}kg\n"
        else:
            summary += "\n--- Growth Milestone History ---\nNo records logged yet.\n"

        # Retrieve 3 most recent health records
        health_logs = (
            db.query(HealthRecord)
            .filter(HealthRecord.child_id == child_id)
            .order_by(HealthRecord.recorded_at.desc())
            .limit(3)
            .all()
        )
        if health_logs:
            summary += "\n--- Health & Medication History ---\n"
            for log in health_logs:
                summary += f"- Date: {log.recorded_at.date()}, Type: {log.record_type}, Info: {log.data}\n"
        else:
            summary += "\n--- Health & Medication History ---\nNo symptoms or alerts logged recently.\n"

        return summary
    except Exception as e:
        return f"[Memory Service Error]: Failed to construct context. {str(e)}"
    finally:
        db.close()
