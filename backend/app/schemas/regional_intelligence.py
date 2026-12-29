"""Qualified M04 and M05 platform contracts, independent of model runtimes."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

YIELD_VERSION='1.0.0-candidate'
YIELD_SCOPE='district-level historical statistical estimate'
YIELD_LIMITATIONS=[
    'No individual-farm prediction',
    'Historical district boundaries may change',
    'Frozen training-history snapshot; no realized prediction-period weather or area',
    'Historical publication dates and revision vintages unavailable; real-time feature availability unverified',
    'No calibrated prediction interval; no unsupported territory or crop extrapolation',
    'Only years within evaluated historical horizon; future-year qualification requires new validation',
]
MOISTURE_SCOPE='Single Berambadi/Bechanahalli monitored site, Karnataka; next-day measured daily mean 50 cm volumetric water content (%) from origin-day measured daily mean at 50 cm.'
MOISTURE_LIMITATIONS=[
    'Persistence is a deterministic, untrained baseline, not a trained ML model.',
    'No validated farm, crop, soil or other-site generalization.',
    'No irrigation-needed labels, water requirement, irrigation dose or agronomic threshold.',
    'No calibrated uncertainty or weather forecast inputs; rapid changes may not be captured.',
    'Observed sensor values subject to documented coverage and repair limitations; 2025 partial year.',
]

class StrictModel(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,allow_inf_nan=False,str_strip_whitespace=True)

class YieldRequest(StrictModel):
    state: str=Field(min_length=1,max_length=128)
    district: str=Field(min_length=1,max_length=128)
    crop: str=Field(min_length=1,max_length=128)
    season: str=Field(min_length=1,max_length=64)
    year: int=Field(ge=2017,le=2022)

class YieldSupport(StrictModel):
    model_version: Literal['1.0.0-candidate']
    states: list[str]=Field(max_length=7500)
    districts: list[str]=Field(max_length=7500)
    crops: list[str]=Field(max_length=7500)
    seasons: list[str]=Field(max_length=7500)
    years: list[int]=Field(max_length=6)
    matching_combinations: int=Field(ge=0,le=7500)

    @model_validator(mode='after')
    def validate_options(self):
        for values,maxlen in [(self.states,128),(self.districts,128),(self.crops,128),(self.seasons,64)]:
            if len(set(values))!=len(values) or any(not v or len(v)>maxlen for v in values):raise ValueError('Invalid qualified support options')
        if self.years not in ([],list(range(2017,2023))) or (self.years and not self.matching_combinations):raise ValueError('Invalid supported historical years')
        return self

class YieldResponse(StrictModel):
    estimated_yield_t_ha: float=Field(ge=0)
    unit: Literal['tonnes/hectare']
    model_version: Literal['1.0.0-candidate']
    scope: Literal['district-level historical statistical estimate']
    prediction_interval: None
    limitations: list[str]

    @model_validator(mode='after')
    def qualify(self):
        if self.limitations!=YIELD_LIMITATIONS:raise ValueError('Invalid yield limitations')
        return self

class MoistureRequest(StrictModel):
    origin_day_vwc_50cm_percent: float=Field(ge=0,le=100)
    measured_scope_confirmed: bool

    @model_validator(mode='after')
    def attest(self):
        if not self.measured_scope_confirmed:raise ValueError('Measured site/depth and coverage must be confirmed')
        return self

class MoistureResponse(StrictModel):
    estimated_next_day_vwc_50cm_percent: float=Field(ge=0,le=100)
    unit: Literal['VWC percent']
    model_version: Literal['3.0.0']
    candidate: Literal['persistence']
    candidate_type: Literal['deterministic_untrained_baseline']
    trained_ml: Literal[False]
    scope: str
    prediction_interval: None
    limitations: list[str]

    @model_validator(mode='after')
    def qualify(self):
        if self.scope!=MOISTURE_SCOPE or self.limitations!=MOISTURE_LIMITATIONS:raise ValueError('Invalid moisture limitations')
        return self
