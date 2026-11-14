"""Experimental physiological signal processing; subject-specific, not clinical."""
import numpy as np
from scipy.signal import butter, sosfiltfilt, find_peaks

def check_signal(samples, fs):
    if not np.isfinite(fs) or fs<=0:raise ValueError('Invalid sample frequency')
    x=np.asarray(samples,dtype=float)
    if x.ndim!=1:raise ValueError('Expected 1D signal')
    valid=np.isfinite(x)
    return {'samples':int(len(x)),'sample_rate_hz':float(fs),'missing_count':int((~valid).sum()),'missing_fraction':float((~valid).mean()) if len(x) else 1.0,'constant_signal':bool(np.ptp(x[valid])<1e-12) if valid.any() else True}

def estimate_rate(samples,fs,kind='ppg'):
    q=check_signal(samples,fs)
    if len(samples)<int(fs*15) or q['missing_fraction']>.02 or q['constant_signal']:
        return {'rate_bpm':None,'quality':'insufficient','metadata':q}
    x=np.asarray(samples,dtype=float)
    if not np.isfinite(x).all():
        # Small gaps may be interpolated but are declared; never silently substitute values.
        idx=np.arange(len(x));good=np.isfinite(x);x=np.interp(idx,idx[good],x[good])
    low,high=(.5,8.0) if kind=='ecg' else (.5,4.0)
    if fs/2<=high:raise ValueError('Sampling frequency too low for selected filter')
    y=sosfiltfilt(butter(3,[low,high],btype='bandpass',fs=fs,output='sos'),x)
    peaks,_=find_peaks(y,distance=max(1,int(fs*.3)),prominence=max(np.std(y)*.35,1e-8))
    if len(peaks)<3:return {'rate_bpm':None,'quality':'insufficient_peaks','metadata':q}
    intervals=np.diff(peaks)/fs
    intervals=intervals[(intervals>=.3)&(intervals<=2)]
    rate=float(60/np.median(intervals)) if len(intervals)>2 else None
    return {'rate_bpm':round(rate,2) if rate else None,'quality':'experimental_estimate' if rate else 'insufficient_peaks','peak_count':int(len(peaks)),'metadata':q,'algorithm':'bandpass_peak_detection_not_validated'}
