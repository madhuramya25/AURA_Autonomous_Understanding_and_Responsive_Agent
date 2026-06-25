"""
AURA Autonomous Engine — 5 AI-Powered Pattern Detectors

Each detector analyzes historical child data and proactively generates
AuraAlert records when anomalies or important patterns are detected.

Detectors:
  1. Irregular Sleep Patterns
  2. Growth Stagnation
  3. Overdue Vaccinations
  4. Missed Meal Plans
  5. Recurring Symptom Trends
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session
from backend.app.database import SessionLocal
from backend.app import models

logger = logging.getLogger("aura.autonomous")

# ---------------------------------------------------------------------------
# Gemini AI Helper — generates warm, parent-friendly alert messages
# ---------------------------------------------------------------------------

async def _generate_ai_message(context: str, alert_type: str) -> str:
    """Use Gemini to generate a warm, empathetic alert message for parents."""
    try:
        import google.genai as genai
        
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            return context  # Fallback to raw context if no API key
        
        client = genai.Client(api_key=api_key)
        
        prompt = f"""You are AURA, a warm and caring AI child care assistant. 
Generate a short, empathetic alert message for a parent based on the following detected pattern.
Keep it under 3 sentences. Be warm, supportive, and actionable. Use emojis sparingly.

Alert Type: {alert_type}
Detected Pattern: {context}

Write the alert message:"""
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        return response.text.strip()
    except Exception as e:
        logger.warning(f"Gemini AI message generation failed: {e}")
        return context


def _create_alert(db: Session, child_id: str, alert_type: str, severity: str, title: str, message: str):
    """Helper to create an AuraAlert if a similar one doesn't already exist within 24h."""
    # Avoid duplicate alerts within 24 hours
    cutoff = datetime.utcnow() - timedelta(hours=24)
    existing = db.query(models.AuraAlert).filter(
        models.AuraAlert.child_id == child_id,
        models.AuraAlert.alert_type == alert_type,
        models.AuraAlert.title == title,
        models.AuraAlert.generated_at >= cutoff
    ).first()
    
    if existing:
        logger.info(f"Skipping duplicate alert: {title} for child {child_id}")
        return None
    
    alert = models.AuraAlert(
        child_id=child_id,
        alert_type=alert_type,
        severity=severity,
        title=title,
        message=message
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    logger.info(f"Alert created: [{severity}] {title} for child {child_id}")
    return alert


# =====================================================================
# DETECTOR 1: Irregular Sleep Patterns 😴
# =====================================================================

async def detect_irregular_sleep(db: Session, child: models.Child) -> Optional[models.AuraAlert]:
    """
    Analyzes the last 7 days of sleep logs for:
    - Average sleep < recommended hours (11-14h for toddlers, 10-13h for preschool)
    - High variance in bedtime (> 1.5 hour variance)
    - Consecutive nights with poor quality ratings
    """
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    sleep_logs = db.query(models.SleepLog).filter(
        models.SleepLog.child_id == child.id,
        models.SleepLog.logged_at >= seven_days_ago
    ).order_by(models.SleepLog.sleep_start.desc()).all()
    
    if len(sleep_logs) < 3:
        return None  # Not enough data
    
    # Calculate age in months
    today = datetime.utcnow().date()
    age_months = (today.year - child.date_of_birth.year) * 12 + (today.month - child.date_of_birth.month)
    
    # Recommended sleep hours by age
    if age_months < 12:
        recommended = 14
    elif age_months < 36:
        recommended = 12.5
    elif age_months < 60:
        recommended = 11.5
    else:
        recommended = 10.5
    
    avg_duration = sum(log.duration_hours for log in sleep_logs) / len(sleep_logs)
    poor_nights = sum(1 for log in sleep_logs if log.quality == "poor")
    
    # Check bedtime variance
    bedtimes = [log.sleep_start.hour + log.sleep_start.minute / 60 for log in sleep_logs]
    avg_bedtime = sum(bedtimes) / len(bedtimes)
    variance = sum((bt - avg_bedtime) ** 2 for bt in bedtimes) / len(bedtimes)
    
    alerts_created = []
    
    if avg_duration < recommended - 1.5:
        severity = "critical" if avg_duration < recommended - 3 else "warning"
        context = f"{child.name} averaged {avg_duration:.1f} hours of sleep over {len(sleep_logs)} nights (recommended: {recommended}h for their age). Deficit: {recommended - avg_duration:.1f}h/night."
        message = await _generate_ai_message(context, "sleep_deficit")
        alert = _create_alert(db, child.id, "sleep", severity, f"Sleep Deficit Detected - {child.name}", message)
        if alert:
            alerts_created.append(alert)
    
    if poor_nights >= 3:
        context = f"{child.name} had {poor_nights} poor quality sleep nights in the last week. This may affect mood, growth, and cognitive development."
        message = await _generate_ai_message(context, "poor_sleep_quality")
        alert = _create_alert(db, child.id, "sleep", "warning", f"Poor Sleep Quality Trend - {child.name}", message)
        if alert:
            alerts_created.append(alert)
    
    if variance > 2.25:  # > 1.5 hour std dev
        context = f"{child.name}'s bedtime varies significantly (variance: {variance:.1f}h²). Irregular sleep schedules can disrupt circadian rhythm and development."
        message = await _generate_ai_message(context, "irregular_bedtime")
        alert = _create_alert(db, child.id, "sleep", "info", f"Irregular Bedtime Pattern - {child.name}", message)
        if alert:
            alerts_created.append(alert)
    
    return alerts_created[-1] if alerts_created else None


# =====================================================================
# DETECTOR 2: Growth Stagnation 📏
# =====================================================================

async def detect_growth_stagnation(db: Session, child: models.Child) -> Optional[models.AuraAlert]:
    """
    Compares last 3+ growth metrics for:
    - Height stagnation (< 0.5cm growth over 2+ months)
    - Weight loss or plateau
    - Sudden BMI shifts
    """
    metrics = db.query(models.GrowthMetric).filter(
        models.GrowthMetric.child_id == child.id
    ).order_by(models.GrowthMetric.recorded_date.asc()).all()
    
    if len(metrics) < 2:
        return None
    
    latest = metrics[-1]
    previous = metrics[-2]
    
    # Calculate days between measurements
    days_diff = (latest.recorded_date - previous.recorded_date).days
    if days_diff < 14:  # Need at least 2 weeks apart
        return None
    
    height_change = latest.height_cm - previous.height_cm
    weight_change = latest.weight_kg - previous.weight_kg
    
    # BMI calculation
    latest_bmi = latest.weight_kg / (latest.height_cm / 100) ** 2
    prev_bmi = previous.weight_kg / (previous.height_cm / 100) ** 2
    bmi_change = latest_bmi - prev_bmi
    
    if height_change < 0.5 and days_diff > 60:
        context = f"{child.name}'s height has barely changed ({height_change:.1f}cm) over {days_diff} days. Current: {latest.height_cm}cm. Previous: {previous.height_cm}cm. This could indicate growth stagnation."
        message = await _generate_ai_message(context, "growth_stagnation")
        return _create_alert(db, child.id, "growth", "warning", f"Growth Stagnation Alert - {child.name}", message)
    
    if weight_change < -0.5:
        severity = "critical" if weight_change < -1.0 else "warning"
        context = f"{child.name} has lost {abs(weight_change):.1f}kg since the last measurement ({days_diff} days ago). Current: {latest.weight_kg}kg."
        message = await _generate_ai_message(context, "weight_loss")
        return _create_alert(db, child.id, "growth", severity, f"Weight Loss Detected - {child.name}", message)
    
    if abs(bmi_change) > 2.0:
        direction = "increase" if bmi_change > 0 else "decrease"
        context = f"{child.name}'s BMI shifted by {bmi_change:+.1f} ({direction}) over {days_diff} days. Current BMI: {latest_bmi:.1f}. This is a significant change worth monitoring."
        message = await _generate_ai_message(context, "bmi_shift")
        return _create_alert(db, child.id, "growth", "info", f"BMI Shift Detected - {child.name}", message)
    
    return None


# =====================================================================
# DETECTOR 3: Overdue Vaccinations 💉
# =====================================================================

async def detect_overdue_vaccinations(db: Session, child: models.Child) -> Optional[models.AuraAlert]:
    """
    Cross-references child's age with standard vaccination schedule.
    Checks health_records of type 'vaccination' to find gaps.
    """
    today = datetime.utcnow().date()
    age_months = (today.year - child.date_of_birth.year) * 12 + (today.month - child.date_of_birth.month)
    
    # Standard vaccination schedule (simplified)
    vaccination_schedule = {
        2: ["DTaP-1", "IPV-1", "Hib-1", "HepB-2", "PCV13-1", "RV-1"],
        4: ["DTaP-2", "IPV-2", "Hib-2", "PCV13-2", "RV-2"],
        6: ["DTaP-3", "HepB-3", "PCV13-3", "RV-3"],
        12: ["MMR-1", "Varicella-1", "HepA-1", "PCV13-4"],
        15: ["DTaP-4", "Hib-4"],
        18: ["HepA-2"],
        48: ["DTaP-5", "IPV-4", "MMR-2", "Varicella-2"],
    }
    
    # Get all vaccination records
    vax_records = db.query(models.HealthRecord).filter(
        models.HealthRecord.child_id == child.id,
        models.HealthRecord.record_type == "vaccination"
    ).all()
    
    recorded_vaccines = set()
    for rec in vax_records:
        if isinstance(rec.data, dict) and "vaccine_name" in rec.data:
            recorded_vaccines.add(rec.data["vaccine_name"])
    
    # Find overdue vaccines
    overdue = []
    for month_due, vaccines in vaccination_schedule.items():
        if age_months >= month_due + 2:  # 2-month grace period
            for vax in vaccines:
                if vax not in recorded_vaccines:
                    overdue.append(f"{vax} (due at {month_due} months)")
    
    if overdue:
        severity = "critical" if len(overdue) > 3 else "warning"
        context = f"{child.name} (age: {age_months} months) appears to be missing these vaccinations: {', '.join(overdue[:5])}{'...' if len(overdue) > 5 else ''}. Total overdue: {len(overdue)}."
        message = await _generate_ai_message(context, "overdue_vaccination")
        return _create_alert(db, child.id, "vaccination", severity, f"Overdue Vaccinations - {child.name}", message)
    
    return None


# =====================================================================
# DETECTOR 4: Missed Meal Plans 🥗
# =====================================================================

async def detect_missed_meals(db: Session, child: models.Child) -> Optional[models.AuraAlert]:
    """
    Checks DailyPlanner for meal-related activities that were not completed.
    Flags when > 40% of meal activities are incomplete for 3+ days.
    """
    three_days_ago = datetime.utcnow().date() - timedelta(days=3)
    
    meal_keywords = ["meal", "lunch", "dinner", "breakfast", "milk", "oats", "fruit", "snack", "feed", "food", "juice"]
    
    # Get all planner items for the last few days
    planner_items = db.query(models.DailyPlanner).filter(
        models.DailyPlanner.child_id == child.id,
        models.DailyPlanner.planner_date >= three_days_ago
    ).all()
    
    # Filter for meal-related items
    meal_items = [
        item for item in planner_items
        if any(kw in item.activity_name.lower() for kw in meal_keywords)
    ]
    
    if len(meal_items) < 3:
        return None  # Not enough meal entries
    
    incomplete_meals = [item for item in meal_items if not item.completed]
    miss_rate = len(incomplete_meals) / len(meal_items)
    
    if miss_rate > 0.4:
        severity = "critical" if miss_rate > 0.7 else "warning"
        missed_names = [item.activity_name for item in incomplete_meals[:4]]
        context = f"{child.name} has {len(incomplete_meals)}/{len(meal_items)} meal-related activities incomplete ({miss_rate*100:.0f}% missed). Incomplete items: {', '.join(missed_names)}."
        message = await _generate_ai_message(context, "missed_meals")
        return _create_alert(db, child.id, "nutrition", severity, f"Missed Meal Plan Alert - {child.name}", message)
    
    return None


# =====================================================================
# DETECTOR 5: Recurring Symptom Trends 🤒
# =====================================================================

async def detect_recurring_symptoms(db: Session, child: models.Child) -> Optional[models.AuraAlert]:
    """
    Analyzes health_records for recurring symptoms within 14 days.
    Flags clusters of 3+ symptom entries or repeated symptom keywords.
    """
    fourteen_days_ago = datetime.utcnow() - timedelta(days=14)
    
    symptom_records = db.query(models.HealthRecord).filter(
        models.HealthRecord.child_id == child.id,
        models.HealthRecord.record_type == "symptom",
        models.HealthRecord.recorded_at >= fourteen_days_ago
    ).order_by(models.HealthRecord.recorded_at.desc()).all()
    
    if len(symptom_records) < 3:
        return None
    
    # Count symptom keywords
    symptom_counts: dict = {}
    for rec in symptom_records:
        symptoms_text = ""
        if isinstance(rec.data, dict):
            symptoms_text = rec.data.get("symptoms", "").lower()
        
        for word in symptoms_text.split():
            clean = word.strip(".,!?;:")
            if len(clean) > 3:  # Skip short words
                symptom_counts[clean] = symptom_counts.get(clean, 0) + 1
    
    # Find recurring symptoms (mentioned 3+ times)
    recurring = {k: v for k, v in symptom_counts.items() if v >= 3}
    
    if recurring:
        top_symptoms = sorted(recurring.items(), key=lambda x: x[1], reverse=True)[:3]
        symptom_list = ", ".join([f"{s[0]} ({s[1]}x)" for s in top_symptoms])
        
        # Check for elevated temperatures
        high_temps = []
        for rec in symptom_records:
            if isinstance(rec.data, dict):
                temp = rec.data.get("temperature", "")
                try:
                    temp_val = float(temp.replace("°F", "").replace("°C", "").strip())
                    if temp_val > 100:  # Fahrenheit
                        high_temps.append(temp_val)
                except (ValueError, AttributeError):
                    pass
        
        severity = "critical" if len(high_temps) >= 2 or len(symptom_records) >= 5 else "warning"
        temp_note = f" Elevated temperatures recorded: {len(high_temps)} instances." if high_temps else ""
        
        context = f"{child.name} shows recurring symptoms over the past 14 days ({len(symptom_records)} entries). Most frequent: {symptom_list}.{temp_note}"
        message = await _generate_ai_message(context, "recurring_symptoms")
        return _create_alert(db, child.id, "symptom", severity, f"Recurring Symptom Pattern - {child.name}", message)
    
    # Even without keyword recurrence, flag high frequency of symptom entries
    if len(symptom_records) >= 5:
        context = f"{child.name} has {len(symptom_records)} symptom entries in the last 14 days. This frequency suggests a persisting health concern worth reviewing with a pediatrician."
        message = await _generate_ai_message(context, "frequent_symptoms")
        return _create_alert(db, child.id, "symptom", "warning", f"Frequent Symptom Logging - {child.name}", message)
    
    return None


# =====================================================================
# MASTER SCAN — Runs all 5 detectors for all children
# =====================================================================

async def run_full_autonomous_scan():
    """
    Master function called by the scheduler.
    Iterates over all children in the system and runs every detector.
    """
    logger.info("=" * 60)
    logger.info("AURA AUTONOMOUS SCAN STARTED at %s", datetime.utcnow().isoformat())
    logger.info("=" * 60)
    
    db = SessionLocal()
    try:
        children = db.query(models.Child).all()
        logger.info(f"Scanning {len(children)} child profile(s)...")
        
        total_alerts = 0
        
        for child in children:
            logger.info(f"--- Scanning child: {child.name} (ID: {child.id}) ---")
            
            detectors = [
                ("Sleep Patterns", detect_irregular_sleep),
                ("Growth Stagnation", detect_growth_stagnation),
                ("Vaccinations", detect_overdue_vaccinations),
                ("Meal Plans", detect_missed_meals),
                ("Symptom Trends", detect_recurring_symptoms),
            ]
            
            for name, detector in detectors:
                try:
                    result = await detector(db, child)
                    if result:
                        total_alerts += 1
                        logger.info(f"  {name}: ALERT GENERATED")
                    else:
                        logger.info(f"  {name}: OK")
                except Exception as e:
                    logger.error(f"  {name}: ERROR — {str(e)}")
        
        logger.info(f"Scan complete. {total_alerts} new alert(s) generated across {len(children)} child(ren).")
    
    finally:
        db.close()
    
    logger.info("=" * 60)
    logger.info("AURA AUTONOMOUS SCAN FINISHED")
    logger.info("=" * 60)
    
    return total_alerts
