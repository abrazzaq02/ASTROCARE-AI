import {useState} from 'react';
import {Download,FileText,ShieldAlert} from 'lucide-react';
import {API,CREW_ID} from './MissionData';

export default function MissionReport(){
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState('');
  async function download(){
    setBusy(true);setMessage('');
    try{
      const response=await fetch(`${API}/api/reports/${CREW_ID}.pdf`);
      if(!response.ok)throw Error(`Report service returned HTTP ${response.status}`);
      const blob=await response.blob();
      if(blob.type!=='application/pdf')throw Error('The server response was not a PDF.');
      const link=document.createElement('a');
      const url=URL.createObjectURL(blob);
      link.href=url;link.download=`astrocare-${CREW_ID}-mission-report.pdf`;link.click();
      URL.revokeObjectURL(url);
      setMessage('Mission report downloaded. It contains only stored demonstration records and cached event data.');
    }catch(error){setMessage(`Report unavailable: ${error instanceof Error?error.message:String(error)}. Start FastAPI and verify the backend report dependency.`)}
    finally{setBusy(false)}
  }
  return <div className="extra-page">
    <div className="page-heading"><div><div className="eyebrow">MISSION ARCHIVE · EXPORT</div><h1>Mission Reports</h1><p>Generate a provenance-aware PDF from SQLite health records and locally cached NASA event data.</p></div></div>
    <div className="mc-banner demo-warning"><strong>SIMULATED CREW DATA</strong><span>Report summaries are not clinical assessments and contain no astronaut radiation-dose estimate.</span></div>
    <section className="mc-card extra-card">
      <h2><FileText size={20}/> ARES-07 · AST-042</h2>
      <p>The report includes the latest seven-record health trends, deterministic demo-rule reasons, cached NASA DONKI event context, source provenance, scientific limitations, and recorded offline synchronization events.</p>
      <p>Research resources are metadata references only; no BIDMC, WESAD, Sleep-EDF, OSDR or GeneLab participant measurements are merged with the fictional crew records.</p>
      <button className="primary-btn" disabled={busy} onClick={()=>void download()}><Download size={16}/>{busy?'Generating PDF…':'Download mission report PDF'}</button>
      {message&&<p role="status" className="mc-api-warning">{message}</p>}
      <p className="mc-disclaimer"><ShieldAlert size={15}/> No clinical validation, diagnosis, medical recommendation, or personal radiation measurement is provided.</p>
    </section>
  </div>;
}
