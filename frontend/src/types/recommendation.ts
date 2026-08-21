export interface CropRecommendationRequest {
  N: number;
  P: number;
  K: number;
  temperature: number;
  humidity: number;
  ph: number;
  rainfall: number;
}

export interface CropPrediction {
  crop: string;
  probability: number;
}

export interface CropRecommendationResponse {
  crop: string;
  confidence: number;
  top_predictions: CropPrediction[];
  model_version: string;
}
