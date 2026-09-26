export interface FertilizerRecommendationRequest {
  District_Name: string;
  Soil_color: string;
  Crop: string;
  Nitrogen: number;
  Phosphorus: number;
  Potassium: number;
  pH: number;
  Rainfall: number;
  Temperature: number;
}

export interface FertilizerRecommendationResponse {
  predicted_fertilizer: string;
  confidence: number;
  model_version: string;
}
