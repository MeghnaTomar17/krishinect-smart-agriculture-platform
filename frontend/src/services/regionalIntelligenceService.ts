import { api } from './api';
export interface YieldInput { state:string;district:string;crop:string;season:string;year:number }
export interface YieldOptions { states:string[];districts:string[];crops:string[];seasons:string[];years:number[];matching_combinations:number;model_version:string }
export interface YieldResult { estimated_yield_t_ha:number;unit:'tonnes/hectare';model_version:string;scope:string;prediction_interval:null;limitations:string[] }
export interface MoistureInput { origin_day_vwc_50cm_percent:number;measured_scope_confirmed:boolean }
export interface MoistureResult { estimated_next_day_vwc_50cm_percent:number;unit:'VWC percent';model_version:string;candidate:'persistence';candidate_type:'deterministic_untrained_baseline';trained_ml:false;scope:string;prediction_interval:null;limitations:string[] }
export interface SavedResult<T> { result:T;recordId?:string;historyStatus?:string }
async function predict<T>(route:string,payload:YieldInput|MoistureInput,fieldId:string):Promise<SavedResult<T>> {
  const r=await api.post<T>(route,payload,{params:{field_id:fieldId || undefined},timeout:25000});
  return {result:r.data,recordId:r.headers['x-prediction-record-id'] as string|undefined,historyStatus:r.headers['x-prediction-history-status'] as string|undefined};
}
export const regionalIntelligenceService={
  async support(params:Partial<Omit<YieldInput,'year'>>):Promise<YieldOptions> { const {data}=await api.get<YieldOptions>('/api/v1/yield-prediction/support',{params,timeout:25000});return data; },
  yieldEstimate:(payload:YieldInput,fieldId:string)=>predict<YieldResult>('/api/v1/yield-prediction',payload,fieldId),
  moistureEstimate:(payload:MoistureInput,fieldId:string)=>predict<MoistureResult>('/api/v1/irrigation-intelligence',payload,fieldId),
};
