import asyncio
import random
from fastapi import FastAPI, Depends, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db import Base, engine, get_db
from app.models import *
from app.security import *
from app.services import *

Base.metadata.create_all(engine)

app = FastAPI(
    title="Smart Traffic Control API",
    version="1.1.0",
    description="SIMULATION MODE — academic traffic management prototype"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def latest(db, junction_id):
    return (
        db.query(TrafficData)
        .filter_by(junction_id=junction_id)
        .order_by(TrafficData.timestamp.desc())
        .first()
    )

def traffic_dict(t):
    return {
        "vehicle_count": t.vehicle_count,
        "average_speed": round(t.average_speed, 1),
        "queue_length": round(t.queue_length, 1),
        "waiting_time": round(t.waiting_time, 1),
        "congestion": round(t.congestion, 1),
    }

@app.get("/health")
def health():
    return {"status": "ok", "mode": "SIMULATION MODE"}

@app.post("/api/auth/login")
def login(payload: dict, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=payload.get("email")).first()
    if not user or not verify_password(payload.get("password", ""), user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {
        "access_token": create_token(user),
        "token_type": "bearer",
        "user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role},
    }

@app.get("/api/auth/me")
def me(user=Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}

@app.get("/api/junctions")
def get_junctions(db: Session = Depends(get_db), user=Depends(current_user)):
    result = []
    for j in db.query(Junction).order_by(Junction.id).all():
        t = latest(db, j.id)
        if not t:
            continue
        incidents = db.query(Incident).filter_by(junction_id=j.id, status="active").all()
        severity = max((x.severity for x in incidents), default=0)
        score = health_score(t.congestion, t.waiting_time, t.queue_length, t.average_speed, severity)
        result.append({
            "id": j.id, "code": j.code, "name": j.name,
            "latitude": j.latitude, "longitude": j.longitude,
            "traffic": traffic_dict(t), "health_score": score,
            "health_label": health_label(score)
        })
    return result

@app.get("/api/traffic/live")
def live_traffic(db: Session = Depends(get_db), user=Depends(current_user)):
    return [
        {"junction_id": j.id, "junction": j.name, **traffic_dict(latest(db, j.id))}
        for j in db.query(Junction).order_by(Junction.id).all()
        if latest(db, j.id)
    ]

@app.get("/api/health/{junction_id}")
def get_health(junction_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    t = latest(db, junction_id)
    if not t:
        raise HTTPException(404, "Junction traffic data not found")
    incidents = db.query(Incident).filter_by(junction_id=junction_id, status="active").all()
    severity = max((x.severity for x in incidents), default=0)
    score = health_score(t.congestion, t.waiting_time, t.queue_length, t.average_speed, severity)
    problems = []
    if t.congestion > 70: problems.append("High traffic density")
    if t.queue_length > 50: problems.append("Long queue")
    if t.average_speed < 30: problems.append("Low average speed")
    if severity: problems.append("Active incident")
    return {
        "score": score, "label": health_label(score), "problems": problems,
        "recommended_actions": [
            "Increase north-road green time",
            "Synchronize neighboring junction",
            "Reduce congestion on east road"
        ]
    }

@app.get("/api/signals/{junction_id}")
def get_signal(junction_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    s = db.query(Signal).filter_by(junction_id=junction_id).first()
    if not s: raise HTTPException(404, "Signal configuration not found")
    return {"north": s.north, "south": s.south, "east": s.east, "west": s.west, "cycle_length": s.cycle_length}

@app.get("/api/predictions")
def get_predictions(junction_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    t = latest(db, junction_id)
    if not t: raise HTTPException(404, "Traffic data not found")
    row = {
        "vehicle_count": t.vehicle_count,
        "historical_traffic": t.historical_traffic,
        "average_speed": t.average_speed,
        "queue_length": t.queue_length,
        "previous_congestion": t.congestion,
        "incident_status": t.incident_status,
    }
    predictions = predictor.predict(row)
    for p in predictions:
        db.add(Prediction(
            junction_id=junction_id,
            horizon_minutes=p["horizon_minutes"],
            congestion=p["congestion"],
            confidence=p["confidence"],
        ))
    db.commit()
    return {"current": t.congestion, "predictions": predictions}

@app.post("/api/signal/recommend")
def recommend(payload: dict, db: Session = Depends(get_db), user=Depends(current_user)):
    junction_id = int(payload["junction_id"])
    signal = db.query(Signal).filter_by(junction_id=junction_id).first()
    t = latest(db, junction_id)
    if not signal or not t: raise HTTPException(404, "Junction/signal data not found")
    current = {"north": signal.north, "south": signal.south, "east": signal.east, "west": signal.west}
    strategies = build_strategies(current, {"vehicle_count": t.vehicle_count, "queue_length": t.queue_length})
    best = min(strategies, key=lambda x: x["average_waiting_time"])
    return {"current": current, "strategies": strategies, "recommendation": best}

@app.post("/api/signal/approve")
def approve(payload: dict, db: Session = Depends(get_db), user=Depends(require_roles("officer", "admin"))):
    junction_id = int(payload["junction_id"])
    signal = db.query(Signal).filter_by(junction_id=junction_id).first()
    if not signal: raise HTTPException(404, "Signal not found")
    previous = {"north": signal.north, "south": signal.south, "east": signal.east, "west": signal.west}
    new = {k: int(payload["recommendation"][k]) for k in ["north", "south", "east", "west"]}

    # Simulated safety/effectiveness evaluation.
    total_change = sum(new.values()) - sum(previous.values())
    success = abs(total_change) <= 80 and new["north"] >= previous["north"]

    if success:
        signal.north, signal.south, signal.east, signal.west = new["north"], new["south"], new["east"], new["west"]
        result, rollback = "successful", "not_required"
        message = "Strategy successful — simulated signal configuration updated."
        current = new
    else:
        result, rollback = "unsuccessful", "rolled_back"
        message = "Strategy unsuccessful — rolling back to previous configuration."
        current = previous

    change = SignalChange(
        junction_id=junction_id, officer_id=user.id,
        previous_timing=previous, new_timing=new,
        expected_wait_reduction=26 if success else -10,
        result=result, rollback_status=rollback
    )
    db.add(change)
    db.add(AuditLog(
        user_id=user.id, action="APPROVE_SIGNAL",
        entity_type="signal", entity_id=signal.id,
        details=f"previous={previous}; new={new}; result={result}; rollback={rollback}"
    ))
    db.commit()
    return {"result": result, "rolled_back": not success, "message": message, "current": current}

@app.post("/api/signal/reject")
def reject(payload: dict, db: Session = Depends(get_db), user=Depends(current_user)):
    db.add(AuditLog(
        user_id=user.id, action="REJECT_SIGNAL",
        entity_type="junction", entity_id=int(payload["junction_id"]),
        details="AI recommendation rejected; no signal timing changed."
    ))
    db.commit()
    return {"message": "Recommendation rejected. No signal timing was changed."}

@app.post("/api/signal/rollback")
def rollback(junction_id: int, db: Session = Depends(get_db), user=Depends(require_roles("officer", "admin"))):
    change = (
        db.query(SignalChange).filter_by(junction_id=junction_id)
        .order_by(SignalChange.created_at.desc()).first()
    )
    signal = db.query(Signal).filter_by(junction_id=junction_id).first()
    if not change or not signal:
        raise HTTPException(404, "No previous signal change available")
    previous = change.previous_timing
    signal.north, signal.south = previous["north"], previous["south"]
    signal.east, signal.west = previous["east"], previous["west"]
    change.rollback_status = "manual_rollback"
    db.add(AuditLog(
        user_id=user.id, action="ROLLBACK_SIGNAL",
        entity_type="signal", entity_id=signal.id,
        details=f"restored={previous}"
    ))
    db.commit()
    return {"message": "Previous signal configuration restored", "current": previous}

@app.get("/api/incidents")
def get_incidents(db: Session = Depends(get_db), user=Depends(current_user)):
    return [{
        "id": i.id, "junction_id": i.junction_id, "type": i.incident_type,
        "severity": i.severity, "description": i.description,
        "status": i.status, "assigned_to": i.assigned_to,
        "created_at": i.created_at.isoformat()
    } for i in db.query(Incident).order_by(Incident.created_at.desc()).all()]

@app.patch("/api/incidents/{incident_id}")
def update_incident(incident_id: int, payload: dict, db: Session = Depends(get_db), user=Depends(current_user)):
    incident = db.get(Incident, incident_id)
    if not incident: raise HTTPException(404, "Incident not found")
    incident.status = payload.get("status", incident.status)
    incident.assigned_to = payload.get("assigned_to", incident.assigned_to)
    db.add(AuditLog(
        user_id=user.id, action="UPDATE_INCIDENT",
        entity_type="incident", entity_id=incident_id, details=str(payload)
    ))
    db.commit()
    return {"message": "Incident updated"}

@app.get("/api/analytics")
def analytics(db: Session = Depends(get_db), user=Depends(current_user)):
    traffic = db.query(TrafficData).all()
    if not traffic:
        raise HTTPException(404, "No traffic data")
    avg = lambda key: round(sum(getattr(x, key) for x in traffic) / len(traffic), 1)
    before = 112.0
    after = avg("waiting_time")
    return {
        "kpis": {
            "average_waiting_time": after,
            "average_speed": avg("average_speed"),
            "average_queue": avg("queue_length"),
            "average_congestion": avg("congestion"),
            "junction_count": db.query(Junction).count(),
            "active_incidents": db.query(Incident).filter(Incident.status != "closed").count()
        },
        "before_after": {
            "before_waiting": before,
            "after_waiting": after,
            "improvement_pct": round((before - after) / before * 100, 1)
        },
        "congestion_trend": [
            {"time": f"{h}:00", "congestion": round(max(10, avg("congestion") + (h % 5) * 4 - 8), 1)}
            for h in range(8, 20)
        ]
    }

@app.get("/api/audit-logs")
def audit_logs(db: Session = Depends(get_db), user=Depends(current_user)):
    return [{
        "id": a.id, "action": a.action, "entity_type": a.entity_type,
        "entity_id": a.entity_id, "details": a.details,
        "created_at": a.created_at.isoformat()
    } for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()]

@app.get("/api/admin/users")
def admin_users(db: Session = Depends(get_db), user=Depends(require_roles("admin"))):
    return [{"id": u.id, "name": u.name, "email": u.email, "role": u.role, "active": u.active}
            for u in db.query(User).all()]

@app.get("/api/admin/junctions")
def admin_junctions(db: Session = Depends(get_db), user=Depends(require_roles("admin"))):
    return [{"id": j.id, "code": j.code, "name": j.name, "latitude": j.latitude, "longitude": j.longitude}
            for j in db.query(Junction).all()]

@app.websocket("/ws/traffic")
async def traffic_socket(socket: WebSocket):
    await socket.accept()
    while True:
        await asyncio.sleep(3)
        await socket.send_json({
            "type": "traffic_update",
            "vehicle_delta": random.randint(-5, 12),
            "congestion_delta": round(random.uniform(-2, 3), 1)
        })
