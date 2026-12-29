import React,{useEffect,useState} from 'react';
import { fieldService } from '../../services/fieldService';
import { getErrorMessage } from '../../services/api';
import type { PredictionRecord } from '../../types/field';
import { PredictionList } from './PredictionList';
import { ErrorNotice,Loading } from '../common/States';
export function IntelligenceHistory({moduleId,fieldId,revision}:{moduleId:'M04'|'M05';fieldId:string;revision:number}):React.ReactElement {
  const [items,setItems]=useState<PredictionRecord[]>([]),[page,setPage]=useState(1),[pages,setPages]=useState(1),[loading,setLoading]=useState(true),[error,setError]=useState(''),[retry,setRetry]=useState(0);
  useEffect(()=>{let active=true;setLoading(true);setError('');setItems([]);fieldService.listPredictions({module_id:moduleId,field_id:fieldId||undefined,page,page_size:20}).then(r=>{if(active){setItems(r.items);setPages(r.pages);}}).catch(e=>{if(active)setError(getErrorMessage(e));}).finally(()=>{if(active)setLoading(false);});return()=>{active=false;};},[moduleId,fieldId,page,revision,retry]);
  return <section className="panel"><h2>{fieldId?'Field reference history':'Your estimate history'}</h2>{loading?<Loading what="prediction history"/>:error?<ErrorNotice message={error} onRetry={()=>setRetry(n=>n+1)}/>:<PredictionList items={items} emptyText="No estimates saved yet."/>}<div className="action-row"><button type="button" className="secondary-button" disabled={loading||page<=1} onClick={()=>setPage(p=>p-1)}>Previous</button><button type="button" className="secondary-button" disabled={loading||page>=pages} onClick={()=>setPage(p=>p+1)}>Next</button></div></section>;
}
