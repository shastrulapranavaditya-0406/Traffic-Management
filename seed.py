from datetime import datetime, timedelta
import random

from app.db import Base, engine, SessionLocal
from app.models import *
from app.security import hash_password

Base.metadata.create_all(engine)
db = SessionLocal()

try:
    # Delete child rows first. This avoids foreign-key failures on reseeding.
    for model in [AuditLog, SignalChange, Incident, Prediction, TrafficData, Signal, Junction, User]:
        db.query(model).delete(synchronize_session=False)
    db.commit()

    users = [
        User(name="Demo Traffic Officer", email="officer@demo.local",
             password_hash=hash_password("officer123"), role="officer"),
        User(name="Demo Administrator", email="admin@demo.local",
             password_hash=hash_password("admin123"), role="admin"),
    ]
    db.add_all(users)

    junction_specs = [
        ("J1", "Ameerpet", 17.4375, 78.4483),
        ("J2", "Punjagutta", 17.4280, 78.4540),
        ("J3", "Begumpet", 17.4435, 78.4630),
        ("J4", "Kukatpally", 17.4849, 78.4138),
        ("J5", "LB Nagar", 17.3457, 78.5522),
        ("J6", "Mehdipatnam", 17.3954, 78.4307),
        ("J7", "Hitech City", 17.4435, 78.3772),
        ("J8", "Secunderabad", 17.4399, 78.4983),
        ("J9", "Miyapur", 17.4969, 78.3570),
        ("J10", "Uppal", 17.4058, 78.5591),
    ]
    junction_objects = [
        Junction(code=code, name=name, latitude=lat, longitude=lon)
        for code, name, lat, lon in junction_specs
    ]
    db.add_all(junction_objects)

    # CRITICAL FIX: force INSERT so PostgreSQL assigns real primary keys now.
    db.flush()

    for j in junction_objects:
        base = random.randint(150, 460)
        speed = random.uniform(18, 55)
        queue = random.uniform(15, 85)
        congestion = max(10, min(98, 100 - speed * 1.2 + queue * .45))
        wait = 35 + congestion * .9

        for h in range(12):
            db.add(TrafficData(
                junction_id=j.id,
                timestamp=datetime.utcnow() - timedelta(hours=11-h),
                vehicle_count=max(40, base + random.randint(-60, 60)),
                historical_traffic=congestion,
                average_speed=max(8, speed + random.uniform(-5, 5)),
                queue_length=max(5, queue + random.uniform(-10, 10)),
                waiting_time=max(10, wait + random.uniform(-12, 12)),
                congestion=max(5, min(100, congestion + random.uniform(-8, 8))),
                incident_status=0
            ))

        db.add(Signal(
            junction_id=j.id, north=60, south=60, east=40, west=40, cycle_length=200
        ))

    # CRITICAL FIX: use actual junction_objects, not assumed IDs 1/4/7.
    incident_specs = [
        (junction_objects[0], "Accident", 4),
        (junction_objects[3], "Road blockage", 3),
        (junction_objects[6], "Construction", 2),
    ]
    for junction, incident_type, severity in incident_specs:
        db.add(Incident(
            junction_id=junction.id,
            incident_type=incident_type,
            severity=severity,
            description="Simulated demo incident.",
            status="active"
        ))

    db.commit()
    print("SUCCESS: Demo database seeded.")
    print("Officer: officer@demo.local / officer123")
    print("Admin:   admin@demo.local / admin123")
    print(f"Junctions created: {len(junction_objects)}")
except Exception:
    db.rollback()
    raise
finally:
    db.close()
