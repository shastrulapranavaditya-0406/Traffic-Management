# AI-Based Predictive Traffic Management and Dynamic Signal Optimization System

**SIMULATION MODE — B.Tech 3rd-year academic prototype**

This project simulates a centralized Hyderabad-style traffic control center. It does NOT connect to real traffic signals, government systems, CCTV feeds, or public infrastructure.

## Stack
- Frontend: React, Vite, Tailwind CSS, Leaflet/OpenStreetMap, Recharts, Axios
- Backend: FastAPI, SQLAlchemy, PostgreSQL, JWT, WebSockets
- AI: Pandas, NumPy, scikit-learn Random Forest
- Simulation: Python fallback + SUMO integration structure

## Windows / VS Code quick start

### 1. PostgreSQL
Install PostgreSQL and create:
- database: `smart_traffic`
- user: `postgres`
- password: `postgres`
- port: `5432`

Or edit `backend/.env` to match your PostgreSQL credentials.

### 2. Backend
Open a VS Code terminal:
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
python seed.py
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 3. Frontend
Open a second VS Code terminal:
```powershell
cd frontend
npm install
npm run dev
```

Open: http://localhost:5173

### Demo login
Officer:
`officer@demo.local` / `officer123`

Administrator:
`admin@demo.local` / `admin123`

## Demo flow
Login → Dashboard → Junction → Predictions → Signal Optimization → Generate Recommendation → Approve/Reject → simulated result → rollback if unsuccessful → Audit Logs → Analytics.

## Important seed fix
The seed script now uses the actual SQLAlchemy junction objects/IDs after insertion. It never assumes junction IDs are 1, 4, and 7, so repeated seeding does not cause the foreign-key error you encountered.

## Health score
30% traffic density + 20% waiting time + 20% queue length + 10% average speed + 10% incident severity + 10% signal efficiency.

80–100 Good, 60–79 Moderate, 40–59 Poor, 0–39 Critical.

## AI
A synthetic Random Forest model predicts congestion 15, 30 and 60 minutes ahead from:
vehicle count, historical traffic, speed, queue length, time of day, day of week, previous congestion and incident status.

## Simulation
`simulation/simulator.py` is a runnable Python fallback. SUMO files are under `simulation/sumo/`; connect TraCI later if desired. No real infrastructure is controlled.

## Project structure
```text
frontend/
backend/
ai/
simulation/
database/
docs/
```
