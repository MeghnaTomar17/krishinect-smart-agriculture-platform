# ML services

This directory contains two existing inference services and placeholders for planned capabilities.

## Existing owner-maintained services

- crop-recommendation/: packaged Crop Recommendation inference service and tests.
- fertilizer-recommendation/: checksum-verified Fertilizer Recommendation inference service and tests.

Their model artifacts, datasets, notebooks, training, evaluation, and model logic are owner-maintained and must not be changed as part of application engineering work.

## Planned placeholders

Yield prediction, price forecasting, disease detection, weather intelligence, irrigation, assistant, and shared ML directories are not complete services merely because their folders or documentation exist. No new model development is represented as complete.

The main backend communicates with the two existing services through HTTP adapters. Deployment integration still requires independent verification. See the [AI module status](../docs/future-ai-modules.md).
