import { api } from './api';

export interface DiseaseLabel { class_index: number; class_label: string; crop: string; disease: string; healthy: boolean; confidence: number }
export interface DiseaseResult { model_version: string; prediction: DiseaseLabel; top_k: DiseaseLabel[]; confidence_calibrated: false; limitations: string[]; gradcam: { media_type: 'image/png'; width: 128; height: 128; encoding: 'base64'; data: string; description: string } | null }
export const diseaseService = {
  async predict(file: File, fieldId: string, location: [number, number] | null, includeGradcam: boolean, progress: (sent: number) => void) {
    const form = new FormData(); form.append('file', file, 'leaf');
    if (fieldId) form.append('field_id', fieldId);
    if (location) { form.append('latitude', String(location[0])); form.append('longitude', String(location[1])); }
    const response = await api.post<DiseaseResult>('/api/v1/disease-detection', form, {
      headers: { 'Content-Type': undefined }, params: { include_gradcam: includeGradcam }, timeout: 45000,
      onUploadProgress: event => progress(event.total ? Math.min(100, Math.round(event.loaded / event.total * 100)) : 0),
    });
    return { result: response.data, recordId: response.headers['x-prediction-record-id'] as string | undefined, historyStatus: response.headers['x-prediction-history-status'] as string | undefined };
  },
};
