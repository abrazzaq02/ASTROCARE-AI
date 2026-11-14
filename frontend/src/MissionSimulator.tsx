import {useEffect,useMemo,useState} from 'react';
import {Activity,AlertTriangle,Pause,Play,Radio,RefreshCw,Satellite,Wind} from 'lucide-react';
import {CartesianGrid,Line,LineChart,ResponsiveContainer,Tooltip,XAxis,YAxis} from 'recharts';
import {localAssessment,type Measurement} from './MissionData';

type ScenarioId='normal-lunar'|'elevated-heart-rate'|'sleep-deprivation'|'solar-transit'|'communications-blackout'|'habitat-anomaly';
type Scenario={
  name:string;
  description:string;
  heart_rate_bpm:number;
  spo2_percent:number;
  sleep_duration_hours:number;
  stress_score:number;
  temperature_celsius:number;
  respiratory_rate_bpm:number;
  habitat_temperature_celsius:number;
  oxygen_percent:number;
  carbon_dioxide_ppm:number;
  pressure_kpa:number;
  event:string;
};
const scenarios:Record<ScenarioId,Scenario>={
  'normal-lunar':{name:'Normal lunar mission',description:'Nominal crew health and habitat values for a local training scenario.',heart_rate_bpm:72,spo2_percent:98,sleep_duration_hours:7.5,stress_score:3,temperature_celsius:36.6,respiratory_rate_bpm:16,habitat_temperature_celsius:22,oxygen_percent:20.9,carbon_dioxide_ppm:800,pressure_kpa:101.3,event:'No simulated mission event.'},
  'elevated-heart-rate':{name:'Elevated heart rate',description:'A simulated heart-rate change is compared with the demonstration baseline.',heart_rate_bpm:118,spo2_percent:97,sleep_duration_hours:7.2,stress_score:5,temperature_celsius:36.8,respiratory_rate_bpm:21,habitat_temperature_celsius:22,oxygen_percent:20.9,carbon_dioxide_ppm:800,pressure_kpa:101.3,event:'SIMULATED physiological trend.'},
  'sleep-deprivation':{name:'Sleep deprivation',description:'Short sleep and an illustrative stress change trigger local workflow rules.',heart_rate_bpm:86,spo2_percent:97,sleep_duration_hours:3.2,stress_score:8,temperature_celsius:36.7,respiratory_rate_bpm:18,habitat_temperature_celsius:22,oxygen_percent:20.9,carbon_dioxide_ppm:800,pressure_kpa:101.3,event:'SIMULATED sleep and stress trend.'},
  'solar-transit':{name:'Solar event during transit',description:'A fictional solar-event notice is injected for training; no dose value is estimated.',heart_rate_bpm:74,spo2_percent:98,sleep_duration_hours:7.3,stress_score:4,temperature_celsius:36.6,respiratory_rate_bpm:16,habitat_temperature_celsius:22,oxygen_percent:20.9,carbon_dioxide_ppm:800,pressure_kpa:101.3,event:'SIMULATED solar event notice · radiation dose unavailable.'},
  'communications-blackout':{name:'Communication blackout',description:'Telemetry is held at its last local sample while the simulated link is unavailable.',heart_rate_bpm:73,spo2_percent:98,sleep_duration_hours:7.4,stress_score:3,temperature_celsius:36.6,respiratory_rate_bpm:16,habitat_temperature_celsius:22,oxygen_percent:20.9,carbon_dioxide_ppm:800,pressure_kpa:101.3,event:'SIMULATED communications blackout.'},
  'habitat-anomaly':{name:'Lunar habitat environmental anomaly',description:'Simulated oxygen, carbon-dioxide, pressure and temperature readings exceed demo review bounds.',heart_rate_bpm:90,spo2_percent:95,sleep_duration_hours:7,stress_score:6,temperature_celsius:36.7,respiratory_rate_bpm:20,habitat_temperature_celsius:30.5,oxygen_percent:18.4,carbon_dioxide_ppm:2200,pressure_kpa:88,event:'SIMULATED habitat environmental anomaly.'},
};
const keys=Object.keys(scenarios) as ScenarioId[];
function sample(scenario:Scenario,step:number):Measurement{
  const wobble=Math.sin(step/2)*2;
  return{
    astronaut_id:'SIM-TRAINING',
    timestamp_utc:new Date().toISOString(),
    heart_rate_bpm:Math.round(scenario.heart_rate_bpm+wobble),
    spo2_percent:scenario.spo2_percent,
    sleep_duration_hours:scenario.sleep_duration_hours,
    sleep_quality_score:null,
    stress_score:scenario.stress_score,
    activity_steps:null,
    activity_minutes:null,
    respiratory_rate_bpm:scenario.respiratory_rate_bpm,
    temperature_celsius:scenario.temperature_celsius,
    source:'SIMULATED',
    quality_status:'ok',
  };
}
export default function MissionSimulator(){
  const [scenarioId,setScenarioId]=useState<ScenarioId>('normal-lunar');
  const [running,setRunning]=useState(false);
  const [speed,setSpeed]=useState(1);
  const [step,setStep]=useState(0);
  const [current,setCurrent]=useState<Measurement|null>(null);
  const [history,setHistory]=useState<Measurement[]>([]);
  const scenario=scenarios[scenarioId];
  const blackout=scenarioId==='communications-blackout';
  useEffect(()=>{
    if(!running)return;
    const timer=window.setInterval(()=>setStep(value=>value+1),Math.max(250,1000/speed));
    return()=>window.clearInterval(timer);
  },[running,speed]);
  useEffect(()=>{
    if(blackout&&step>0)return;
    const next=sample(scenario,step);
    setCurrent(next);
    setHistory(records=>[...records,next].slice(-30));
  },[blackout,scenario,step]);
  const assessment=useMemo(()=>current?localAssessment(current,[]):null,[current]);
  const environmentFlags=[
    scenario.oxygen_percent<19.5?`Oxygen ${scenario.oxygen_percent}% below illustrative review bound 19.5%`:null,
    scenario.carbon_dioxide_ppm>1000?`CO₂ ${scenario.carbon_dioxide_ppm} ppm above illustrative review bound 1000 ppm`:null,
    scenario.pressure_kpa<90||scenario.pressure_kpa>110?`Cabin pressure ${scenario.pressure_kpa} kPa outside illustrative review band 90–110 kPa`:null,
    scenario.habitat_temperature_celsius<18||scenario.habitat_temperature_celsius>28?`Habitat temperature ${scenario.habitat_temperature_celsius} °C outside illustrative review band 18–28 °C`:null,
  ].filter((value):value is string=>Boolean(value));
  const responseReasons=[...(assessment?.reasons.map(reason=>reason.detail)||[]),...environmentFlags];
  const responseStatus=responseReasons.length?'WATCH':assessment?.status||'NO DATA';
  const copilotPreview=blackout
    ?'The simulated communications link is down. No new telemetry is available; the last local sample is retained. No server synchronization is implied.'
    :`Scenario "${scenario.name}" is SIMULATED. ${responseReasons.join(' ')||'No illustrative rule was triggered.'} NASA event context and personal radiation dose are not inferred by this training preview.`;
  function choose(id:ScenarioId){setRunning(false);setScenarioId(id);setStep(0);setCurrent(null);setHistory([])}
  function reset(){const baseline=sample(scenario,0);setRunning(false);setStep(0);setCurrent(baseline);setHistory(blackout?[]:[baseline]);}
  const chart=history.map((reading,index)=>({step:index+1,heart_rate_bpm:reading.heart_rate_bpm,spo2_percent:reading.spo2_percent}));
  return <div className="extra-page">
    <div className="page-heading"><div><div className="eyebrow">MISSION TRAINING · LOCAL SIMULATION</div><h1>Mission Simulator</h1><p>Exercise Digital Twin and demo alert responses without writing simulation telemetry to the mission database.</p></div></div>
    <div className="mc-banner demo-warning"><strong>SIMULATED ONLY</strong><span>Generated readings are local training data; never NASA observations or personal radiation dose.</span></div>
    <section className="mc-card extra-card">
      <div className="mc-section-title"><h2><Activity size={19}/> Scenario controls</h2><span>{running?'SIM RUNNING':'PAUSED'}</span></div>
      <div className="research-actions">
        <label>Scenario<select value={scenarioId} onChange={event=>choose(event.target.value as ScenarioId)}>{keys.map(key=><option key={key} value={key}>{scenarios[key].name}</option>)}</select></label>
        <label>Simulation speed<select value={speed} onChange={event=>setSpeed(Number(event.target.value))}><option value={0.5}>0.5×</option><option value={1}>1×</option><option value={2}>2×</option><option value={4}>4×</option></select></label>
        <button className="primary-btn" onClick={()=>setRunning(value=>!value)}>{running?<Pause size={15}/>:<Play size={15}/>} {running?'Pause':'Start'}</button>
        <button className="secondary-btn" onClick={reset}><RefreshCw size={15}/> Reset</button>
      </div>
      <p>{scenario.description}</p>
    </section>
    <div className="extra-grid">
      <section className="mc-card extra-card"><h2><Activity size={19}/> Digital Twin response · SIMULATED</h2>
        {current&&<div className="mission-data-grid">
          {[['Heart rate',current.heart_rate_bpm,'bpm'],['SpO₂',current.spo2_percent,'%'],['Sleep',current.sleep_duration_hours,'h'],['Stress',current.stress_score,'/10'],['Temperature',current.temperature_celsius,'°C'],['Respiration',current.respiratory_rate_bpm,'/min']].map(([label,value,unit])=><div className="mc-vital" key={String(label)}><strong>{label}</strong><div className="mc-vital-value">{value}<small> {unit}</small></div><span className="mc-vital-source">SIMULATED · {current.timestamp_utc}</span></div>)}
        </div>}
        <p className="mc-disclaimer">Input source SIMULATED · quality {current?.quality_status||'missing'} · local profile comparison only.</p>
      </section>
      <section className="mc-card extra-card"><h2><AlertTriangle size={19}/> Explainable response</h2>
        <div className="research-tag">{responseStatus} · ILLUSTRATIVE RULES</div>
        <p>{scenario.event}</p>
        {responseReasons.length?responseReasons.map((reason,index)=><p className="mission-reason" key={`${scenarioId}-${index}`}><Wind size={15}/>{reason}</p>):<p>No local health or habitat rule was triggered by this scenario.</p>}
        <p><strong>Suggested workflow:</strong> {assessment?.action||'Start the simulator to create a sample.'}</p>
        {scenarioId==='solar-transit'&&<p><Satellite size={15}/> The event is fictional. NASA DONKI event records do not quantify crew exposure.</p>}
        <div className="offline-assessment"><strong>Copilot dry-run preview · local deterministic template</strong><p>{copilotPreview}</p></div>
      </section>
    </div>
    <section className="mc-card extra-card">
      <div className="mc-section-title"><h2>Telemetry replay</h2><span>{blackout?'LINK LOST · SAMPLE HELD':`${history.length} SIMULATED samples`}</span></div>
      {chart.length?<div style={{height:260,width:'100%'}}><ResponsiveContainer><LineChart data={chart}><CartesianGrid stroke="#253F68" strokeDasharray="3 5"/><XAxis dataKey="step" tick={{fill:'#91B1D8'}}/><YAxis tick={{fill:'#91B1D8'}}/><Tooltip contentStyle={{background:'#091C3C',color:'white',border:'1px solid #2767BE'}}/><Line dataKey="heart_rate_bpm" name="Heart rate · simulated" stroke="#22D3EE" strokeWidth={2}/><Line dataKey="spo2_percent" name="SpO₂ · simulated" stroke="#8F9CFF" strokeWidth={2}/></LineChart></ResponsiveContainer></div>:<p>Start a scenario to populate this local simulation.</p>}
      <p className="mc-disclaimer"><Radio size={14}/> Simulator state is held in browser memory only. It is not uploaded or synchronized to SQLite.</p>
    </section>
  </div>;
}
