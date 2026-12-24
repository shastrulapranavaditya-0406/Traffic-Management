import React, {useEffect, useState} from "react";
import {createRoot} from "react-dom/client";
import {MapContainer, TileLayer, CircleMarker, Popup} from "react-leaflet";
import {LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar} from "recharts";
import axios from "axios";
import "leaflet/dist/leaflet.css";
import "./style.css";

const api = axios.create();
api.interceptors.request.use(config => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

const menu = ["Dashboard","Live Traffic","Junctions","Predictions","Signal Optimization","Incidents","Analytics","Audit Logs","Settings"];

function Login({onLogin}) {
  const [email,setEmail] = useState("officer@demo.local");
  const [password,setPassword] = useState("officer123");
  const [error,setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    try {
      const r = await api.post("/api/auth/login",{email,password});
      localStorage.setItem("token",r.data.access_token);
      onLogin(r.data.user);
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed");
    }
  }

  return <div className="login">
    <form onSubmit={submit} className="loginbox">
      <div className="sim">SIMULATION MODE</div>
      <h1>🚦 Smart Traffic Control</h1>
      <p>AI predictive traffic management prototype</p>
      <input value={email} onChange={e=>setEmail(e.target.value)} placeholder="Email"/>
      <input type="password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Password"/>
      {error && <div className="error">{error}</div>}
      <button>Sign in</button>
      <small>Officer: officer@demo.local / officer123<br/>Admin: admin@demo.local / admin123</small>
    </form>
  </div>;
}

function Stat({label,value}) {
  return <div className="card stat"><span>{label}</span><strong>{value}</strong></div>;
}

function TrafficMap({junctions,onSelect}) {
  const colors = {Good:"#22c55e",Moderate:"#eab308",Poor:"#f97316",Critical:"#ef4444"};
  return <div className="map">
    <MapContainer center={[17.43,78.45]} zoom={11} style={{height:"100%"}}>
      <TileLayer attribution="© OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/>
      {junctions.map(j=>
        <CircleMarker key={j.id} center={[j.latitude,j.longitude]} radius={10}
          pathOptions={{color:colors[j.health_label],fillColor:colors[j.health_label],fillOpacity:.85}}
          eventHandlers={{click:()=>onSelect(j)}}>
          <Popup><b>{j.name}</b><br/>Congestion: {j.traffic.congestion}%<br/>Health: {j.health_score}/100</Popup>
        </CircleMarker>
      )}
    </MapContainer>
  </div>;
}

function Dashboard({junctions,analytics,onSelect}) {
  return <>
    <h2>Central Traffic Dashboard</h2>
    <p className="muted">Hyderabad-style simulated traffic network</p>
    <div className="stats">
      <Stat label="Overall Congestion" value={`${analytics?.kpis?.average_congestion ?? 0}%`}/>
      <Stat label="Active Incidents" value={analytics?.kpis?.active_incidents ?? 0}/>
      <Stat label="Average Waiting" value={`${analytics?.kpis?.average_waiting_time ?? 0}s`}/>
      <Stat label="Average Speed" value={`${analytics?.kpis?.average_speed ?? 0} km/h`}/>
      <Stat label="Monitored Junctions" value={junctions.length}/>
      <Stat label="Critical Junctions" value={junctions.filter(j=>j.health_label==="Critical").length}/>
    </div>
    <div className="two">
      <TrafficMap junctions={junctions} onSelect={onSelect}/>
      <div className="card">
        <h3>Junction Health</h3>
        {junctions.map(j=>
          <button className="junctionrow" key={j.id} onClick={()=>onSelect(j)}>
            <span>{j.name}<small>{j.traffic.vehicle_count} vehicles</small></span>
            <b>{j.health_score}</b>
          </button>
        )}
      </div>
    </div>
  </>;
}

function Predictions({junction}) {
  const [data,setData] = useState(null);
  useEffect(()=>{if(junction) api.get(`/api/predictions?junction_id=${junction.id}`).then(r=>setData(r.data));},[junction]);
  if(!junction) return <div className="card empty">Select a junction first.</div>;
  const chart = [{h:"Now",v:data?.current||0},...(data?.predictions||[]).map(p=>({h:`${p.horizon_minutes}m`,v:p.congestion}))];
  return <>
    <h2>AI Congestion Prediction</h2>
    <div className="card chart">
      <h3>{junction.name}</h3>
      <ResponsiveContainer>
        <LineChart data={chart}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="h"/><YAxis domain={[0,100]}/><Tooltip/><Line type="monotone" dataKey="v" strokeWidth={3}/></LineChart>
      </ResponsiveContainer>
      <div className="stats mini">{chart.map(x=><Stat key={x.h} label={x.h} value={`${x.v}%`}/>)}</div>
    </div>
  </>;
}

function Optimize({junction}) {
  const [data,setData] = useState(null);
  const [message,setMessage] = useState("");
  if(!junction) return <div className="card empty">Select a junction first.</div>;

  async function recommend() {
    setMessage("");
    setData((await api.post("/api/signal/recommend",{junction_id:junction.id})).data);
  }
  async function approve() {
    const r = await api.post("/api/signal/approve",{junction_id:junction.id,recommendation:data.recommendation.timing});
    setMessage(r.data.message);
  }
  async function reject() {
    const r = await api.post("/api/signal/reject",{junction_id:junction.id});
    setMessage(r.data.message);
  }

  return <>
    <div className="head"><div><h2>Signal Optimization</h2><p className="muted">{junction.name} · human approval required</p></div><button onClick={recommend}>Generate AI Recommendation</button></div>
    {message && <div className="notice">{message}</div>}
    {data && <>
      <div className="stats">
        {data.strategies.map(s=><div className="card" key={s.strategy}><span>Strategy {s.strategy}</span><strong>{s.average_waiting_time}s</strong><em>{s.improvement_pct}% expected improvement</em></div>)}
      </div>
      <div className="card">
        <h3>AI Recommendation</h3>
        <div className="timings">{Object.entries(data.recommendation.timing).map(([k,v])=><div key={k}><span>{k}</span><b>{data.current[k]} → {v}s</b></div>)}</div>
        <button onClick={approve}>APPROVE</button> <button className="danger" onClick={reject}>REJECT</button>
      </div>
    </>}
  </>;
}

function Table({title,children}) {return <><h2>{title}</h2><div className="card table">{children}</div></>}

function Incidents() {
  const [rows,setRows]=useState([]);
  const load=()=>api.get("/api/incidents").then(r=>setRows(r.data));
  useEffect(load,[]);
  async function update(i){await api.patch(`/api/incidents/${i.id}`,{status:i.status==="active"?"acknowledged":"closed"});load();}
  return <Table title="Incident Management"><table><thead><tr><th>Type</th><th>Junction</th><th>Severity</th><th>Status</th><th>Description</th><th/></tr></thead><tbody>
    {rows.map(i=><tr key={i.id}><td>{i.type}</td><td>J{i.junction_id}</td><td>{i.severity}/5</td><td>{i.status}</td><td>{i.description}</td><td><button onClick={()=>update(i)}>{i.status==="active"?"Acknowledge":"Close"}</button></td></tr>)}
  </tbody></table></Table>;
}

function Analytics({data}) {
  const trend=data?.congestion_trend||[];
  const beforeAfter=[{name:"Before",value:data?.before_after?.before_waiting||112},{name:"After",value:data?.before_after?.after_waiting||78}];
  return <>
    <h2>Analytics</h2>
    <div className="two">
      <div className="card chart"><h3>Congestion Trend</h3><ResponsiveContainer><LineChart data={trend}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="time"/><YAxis/><Tooltip/><Line dataKey="congestion" strokeWidth={3}/></LineChart></ResponsiveContainer></div>
      <div className="card chart"><h3>Before vs After Optimization</h3><ResponsiveContainer><BarChart data={beforeAfter}><XAxis dataKey="name"/><YAxis/><Tooltip/><Bar dataKey="value"/></BarChart></ResponsiveContainer><b>Improvement: {data?.before_after?.improvement_pct||0}%</b></div>
    </div>
  </>;
}

function Audit() {
  const [rows,setRows]=useState([]);
  useEffect(()=>{api.get("/api/audit-logs").then(r=>setRows(r.data));},[]);
  return <Table title="Audit Logs"><table><thead><tr><th>Time</th><th>Action</th><th>Entity</th><th>Details</th></tr></thead><tbody>
    {rows.map(x=><tr key={x.id}><td>{new Date(x.created_at).toLocaleString()}</td><td>{x.action}</td><td>{x.entity_type} #{x.entity_id}</td><td>{x.details}</td></tr>)}
  </tbody></table></Table>;
}

function App() {
  const [user,setUser]=useState(null);
  const [page,setPage]=useState("Dashboard");
  const [junctions,setJunctions]=useState([]);
  const [analytics,setAnalytics]=useState(null);
  const [junction,setJunction]=useState(null);

  async function load() {
    try {
      const [j,a]=await Promise.all([api.get("/api/junctions"),api.get("/api/analytics")]);
      setJunctions(j.data); setAnalytics(a.data);
    } catch(e) {}
  }

  useEffect(()=>{
    if(!user) return;
    load();
    const ws=new WebSocket(`ws://${location.host}/ws/traffic`);
    ws.onmessage=()=>load();
    return()=>ws.close();
  },[user]);

  if(!user) return <Login onLogin={setUser}/>;

  let content;
  if(page==="Dashboard") content=<Dashboard junctions={junctions} analytics={analytics} onSelect={j=>{setJunction(j);setPage("Predictions")}}/>;
  else if(page==="Live Traffic") content=<Table title="Live Traffic"><table><tbody>{junctions.map(j=><tr key={j.id}><td>{j.name}</td><td>{j.traffic.vehicle_count} vehicles</td><td>{j.traffic.congestion}%</td><td>{j.traffic.average_speed} km/h</td><td>{j.traffic.queue_length} m</td></tr>)}</tbody></table></Table>;
  else if(page==="Junctions") content=<><h2>Junctions</h2><div className="cards">{junctions.map(j=><button className="card left" key={j.id} onClick={()=>setJunction(j)}><b>{j.name}</b><span>Health {j.health_score}/100</span><span>Congestion {j.traffic.congestion}%</span></button>)}</div></>;
  else if(page==="Predictions") content=<Predictions junction={junction}/>;
  else if(page==="Signal Optimization") content=<Optimize junction={junction}/>;
  else if(page==="Incidents") content=<Incidents/>;
  else if(page==="Analytics") content=<Analytics data={analytics}/>;
  else if(page==="Audit Logs") content=<Audit/>;
  else content=<div className="card empty">Settings and administrator management are available through the protected admin APIs in Swagger.</div>;

  return <div className="app">
    <aside><h1>🚦 Smart Traffic</h1><div className="sim">SIMULATION MODE</div>{menu.map(m=><button key={m} className={m===page?"active":""} onClick={()=>setPage(m)}>{m}</button>)}</aside>
    <main><header><span>● SYSTEM ONLINE</span><span>{user.name} · {user.role} <button onClick={()=>{localStorage.removeItem("token");setUser(null)}}>Logout</button></span></header><section>{content}</section></main>
  </div>;
}

createRoot(document.getElementById("root")).render(<App/>);
