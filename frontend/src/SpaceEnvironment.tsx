import {useEffect,useState} from 'react';
import {ExternalLink,RefreshCw,Satellite,Sun} from 'lucide-react';
import {API} from './MissionData';

type WeatherEvent={event_type:string;event_time:string|null;peak_time?:string|null;classification?:string|null;description?:string|null;source_location?:string|null;source_url:string;catalog_url:string};
type Weather={status:string;retrieved_at:string|null;source:string;events:WeatherEvent[];error?:string;failed_sources?:Record<string,string>;scope:string};
type PowerData={status:string;retrieved_at:string|null;source:string;units:Record<string,{units?:string;longname?:string}>;measurements:Record<string,Record<string,number>>;error?:string;scope:string;source_url?:string};
const WEATHER_CACHE='astrocare-nasa-donki-v1';
const POWER_CACHE='astrocare-nasa-power-v1';
function cached<T>(key:string):T|null{try{return JSON.parse(localStorage.getItem(key)||'null') as T|null}catch{return null}}
export default function SpaceEnvironment(){
  const [weather,setWeather]=useState<Weather|null>(()=>cached<Weather>(WEATHER_CACHE));
  const [power,setPower]=useState<PowerData|null>(()=>cached<PowerData>(POWER_CACHE));
  const [weatherLoading,setWeatherLoading]=useState(false);
  const [powerLoading,setPowerLoading]=useState(false);
  const [weatherError,setWeatherError]=useState('');
  const [powerError,setPowerError]=useState('');
  async function loadWeather(forceRefresh=false){
    setWeatherLoading(true);setWeatherError('');
    try{
      const response=await fetch(`${API}/api/space-weather${forceRefresh?'?refresh=true':''}`);
      if(!response.ok)throw Error(`HTTP ${response.status}`);
      const received:Weather=await response.json();
      const data=received.status==='unavailable'&&weather&&weather.status!=='unavailable'
        ?{...weather,status:'stale_cache',error:'NASA DONKI unavailable; showing this browser-cached response.'}
        :received;
      setWeather(data);localStorage.setItem(WEATHER_CACHE,JSON.stringify(data));
    }catch{setWeatherError('NASA DONKI could not be reached. The last browser-cached response, if any, remains labeled with its retrieval time.')}
    finally{setWeatherLoading(false)}
  }
  async function loadPower(forceRefresh=false){
    setPowerLoading(true);setPowerError('');
    try{
      const response=await fetch(`${API}/api/space-environment/power?latitude=28.57&longitude=-80.65${forceRefresh?'&refresh=true':''}`);
      if(!response.ok)throw Error(`HTTP ${response.status}`);
      const received:PowerData=await response.json();
      const data=received.status==='unavailable'&&power&&power.status!=='unavailable'
        ?{...power,status:'stale_cache',error:'NASA POWER unavailable; showing this browser-cached response for the last query.'}
        :received;
      setPower(data);localStorage.setItem(POWER_CACHE,JSON.stringify(data));
    }catch{setPowerError('NASA POWER could not be reached. No environmental values were generated.')}
    finally{setPowerLoading(false)}
  }
  useEffect(()=>{void loadWeather();void loadPower()},[]);
  return <div className="extra-page">
    <div className="page-heading"><div><div className="eyebrow">SPACE ENVIRONMENT · NASA DATA SOURCES</div><h1>Space Environment</h1><p>NASA DONKI event context and NASA POWER Earth-based environmental data, kept separate from crew telemetry.</p></div></div>
    <div className="mc-banner demo-warning"><strong>NO PERSONAL DOSE MEASURED</strong><span>DONKI event records do not quantify astronaut radiation exposure. NASA POWER is not a cabin or deep-space radiation measurement.</span></div>
    <section className="mc-card extra-card">
      <div className="mc-section-title"><h2><Satellite size={19}/> NASA DONKI event timeline</h2><button className="secondary-btn" disabled={weatherLoading} onClick={()=>void loadWeather(true)}><RefreshCw size={15}/> Refresh NASA events</button></div>
      <p>{weather?.status==='verified'||weather?.status==='partial'?'LIVE NASA DATA':weather?.status==='cached'?'CACHED NASA DATA':weather?.status==='stale_cache'?'STALE NASA CACHE':'NASA DATA UNAVAILABLE'} · {weather?.source||'NASA DONKI'} · Status: {weather?.status||'not loaded'} · Retrieved: {weather?.retrieved_at||'—'}</p>
      {weatherError&&<p role="status" className="mc-api-warning">{weatherError}</p>}
      {weather?.error&&<p className="mc-api-warning">{weather.error}</p>}
      {weather?.failed_sources&&Object.keys(weather.failed_sources).length>0&&<p>Some DONKI catalogs were unavailable: {Object.keys(weather.failed_sources).join(', ')}.</p>}
      {weather?.events?.length?weather.events.slice().reverse().map((event,index)=><article className="wellbeing-event" key={`${event.event_type}-${event.event_time}-${index}`}>
        <strong>{event.event_type} {event.classification||'event'} · {event.event_time||'time not reported'}</strong>
        <small>{event.peak_time?`Peak: ${event.peak_time} · `:''}{event.source_location||'Location not reported'}{event.description?` · ${event.description}`:''}</small>
        <a href={event.source_url} target="_blank" rel="noreferrer">NASA DONKI record <ExternalLink size={13}/></a>
      </article>):<p>No verified NASA event records available. No simulated solar events are shown here.</p>}
      <a href="https://api.nasa.gov/" target="_blank" rel="noreferrer" className="secondary-btn inline-cta"><ExternalLink size={14}/> NASA Open APIs</a>
    </section>
    <section className="mc-card extra-card">
      <div className="mc-section-title"><h2><Sun size={19}/> NASA POWER · Earth-based research context</h2><button className="secondary-btn" disabled={powerLoading} onClick={()=>void loadPower(true)}><RefreshCw size={15}/> Refresh POWER</button></div>
      <p>{power?.status==='verified'?'LIVE NASA DATA':power?.status==='cached'?'CACHED NASA DATA':power?.status==='stale_cache'?'STALE NASA CACHE':'NASA DATA UNAVAILABLE'} · NASA POWER daily solar parameters for Cape Canaveral-area coordinates (28.57, −80.65). Source: {power?.source||'NASA POWER'} · Status: {power?.status||'not loaded'} · Retrieved: {power?.retrieved_at||'—'}</p>
      {powerError&&<p role="status" className="mc-api-warning">{powerError}</p>}
      {power?.error&&<p className="mc-api-warning">{power.error}</p>}
      <div className="wellbeing-event"><strong>Scientific boundary</strong><small>{power?.scope||'Earth surface solar observations are not measurements of astronaut cabin conditions, spacecraft shielding, or deep-space dose.'}</small></div>
      {power?.measurements&&Object.entries(power.measurements).map(([parameter,values])=><div className="wellbeing-event" key={parameter}>
        <strong>{power.units?.[parameter]?.longname||parameter} · {power.units?.[parameter]?.units||'unit not reported'}</strong>
        <small>{Object.entries(values).slice(-7).map(([day,value])=>`${day}: ${value===-999?'missing':value}`).join(' · ')||'No values reported'}</small>
      </div>)}
      {power?.source_url&&<a href={power.source_url} target="_blank" rel="noreferrer" className="secondary-btn inline-cta"><ExternalLink size={14}/> NASA POWER response</a>}
      <a href="https://power.larc.nasa.gov/" target="_blank" rel="noreferrer" className="secondary-btn inline-cta"><ExternalLink size={14}/> NASA POWER project</a>
    </section>
  </div>;
}
