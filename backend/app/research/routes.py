from datetime import datetime,timezone
from fastapi import APIRouter,HTTPException,Query
from pydantic import BaseModel,Field
from .analytics import fuse,validate_series
from dataset_adapters.adapters import DATASETS
router=APIRouter(prefix='/api/advanced',tags=['Advanced experimental intelligence'])
class AnalysisRequest(BaseModel):
    astronaut_id:str=Field(min_length=3,max_length=60)
    readings:list[dict]=Field(min_length=1,max_length=365)
    mission_phase:str=Field(default='transit',max_length=40)
    baseline_window:int=Field(default=28,ge=7,le=180)
    minimum_points:int=Field(default=7,ge=3,le=90)

@router.get('/datasets')
def datasets():return {'datasets':DATASETS,'download_status':'No third-party participant raw recordings bundled; selected-file import CLI provided','separation':'Ground-based research never entered into astronaut simulated telemetry'}

@router.post('/analyze')
def analyze(req:AnalysisRequest):
    if req.minimum_points>req.baseline_window:raise HTTPException(422,'minimum_points must not exceed baseline_window')
    quality=validate_series(req.readings)
    if not quality['valid']:raise HTTPException(422,{'data_quality':quality})
    return {'astronaut_id':req.astronaut_id,'source':'user_supplied_readings','mode':'research_prototype','data_quality':quality, **fuse(req.readings,req.mission_phase,req.baseline_window,req.minimum_points)}
