from datetime import datetime
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

def clamp(x, low=0, high=100):
    return max(low, min(high, x))

def health_score(density, wait, queue, speed, incident, efficiency=75):
    # Normalize demo metrics to 0-100 penalty values.
    penalty = (
        .30 * clamp(density) +
        .20 * clamp(wait / 2) +
        .20 * clamp(queue) +
        .10 * clamp(100 - speed * 2) +
        .10 * clamp(incident * 20) +
        .10 * clamp(100 - efficiency)
    )
    return round(clamp(100 - penalty), 1)

def health_label(score):
    if score >= 80: return "Good"
    if score >= 60: return "Moderate"
    if score >= 40: return "Poor"
    return "Critical"

class Predictor:
    def __init__(self):
        rng = np.random.default_rng(42)
        n = 1600
        hour = rng.integers(0, 24, n)
        day = rng.integers(0, 7, n)
        vehicles = rng.integers(20, 500, n)
        historical = np.clip(vehicles / 5 + rng.normal(0, 8, n), 0, 100)
        speed = np.clip(70 - vehicles / 8 + rng.normal(0, 4, n), 5, 70)
        queue = np.clip(vehicles / 8 + rng.normal(0, 5, n), 0, 100)
        previous = np.clip(historical + rng.normal(0, 7, n), 0, 100)
        incident = rng.integers(0, 2, n)
        rush = (((hour >= 7) & (hour <= 10)) | ((hour >= 17) & (hour <= 20))).astype(int)
        target = np.clip(
            .30 * vehicles / 5 + .20 * historical + .15 * (100 - speed) +
            .15 * queue + .10 * previous + 10 * rush + 12 * incident +
            rng.normal(0, 4, n), 0, 100
        )
        X = pd.DataFrame({
            "vehicle_count": vehicles, "historical_traffic": historical,
            "average_speed": speed, "queue_length": queue, "hour": hour,
            "day_of_week": day, "previous_congestion": previous,
            "incident_status": incident
        })
        self.model = RandomForestRegressor(
            n_estimators=120, random_state=42, min_samples_leaf=2
        ).fit(X, target)

    def predict(self, row):
        now = datetime.now()
        result = []
        for horizon, growth in [(15, 1.04), (30, 1.10), (60, 1.15)]:
            features = {
                "vehicle_count": row["vehicle_count"],
                "historical_traffic": row["historical_traffic"],
                "average_speed": row["average_speed"],
                "queue_length": row["queue_length"],
                "hour": (now.hour + (now.minute + horizon) // 60) % 24,
                "day_of_week": now.weekday(),
                "previous_congestion": min(100, row["previous_congestion"] * growth),
                "incident_status": row["incident_status"],
            }
            value = float(self.model.predict(pd.DataFrame([features]))[0])
            result.append({
                "horizon_minutes": horizon,
                "congestion": round(float(np.clip(value + horizon / 15, 0, 100)), 1),
                "confidence": round(max(.72, .93 - horizon / 500), 2),
            })
        return result

predictor = Predictor()

def build_strategies(signal, traffic):
    base_wait = 55 + traffic["vehicle_count"] * .18
    current_total = sum(signal.values())
    deltas = [(15, 5, -10, -10), (10, 5, -5, -5), (5, 5, -5, -5), (20, 0, -10, -10)]
    strategies = []
    for number, delta in enumerate(deltas, 1):
        timing = {
            key: max(10, signal[key] + delta[i])
            for i, key in enumerate(["north", "south", "east", "west"])
        }
        improvement = .12 + number * .025
        if abs(sum(timing.values()) - current_total) > 80:
            improvement -= .18
        wait = max(20, base_wait * (1 - improvement))
        queue = max(5, traffic["queue_length"] * (1 - improvement * .8))
        strategies.append({
            "strategy": number,
            "timing": timing,
            "average_waiting_time": round(wait, 1),
            "queue_length": round(queue, 1),
            "improvement_pct": round(improvement * 100, 1),
        })
    return strategies
