import {render, screen, fireEvent, waitFor} from '@testing-library/react';
import {beforeEach, describe, expect, it, vi} from 'vitest';
import PriceForecasting from './PriceForecasting';

const {get,post}=vi.hoisted(()=>({get:vi.fn(),post:vi.fn()}));
vi.mock('../../services/api',()=>({api:{get,post},getErrorMessage:()=> 'Service unavailable'}));
const series={series_id:'a'.repeat(64),state:'Maharashtra',district:'D',market:'M',commodity:'Wheat',commodity_code:'1',variety:'Other',grade:'FAQ'};
const metadata={forecast_status:'unavailable',history_available:true,history_cutoff:'2024-12-29',forecast_cutoff:null,limitations:'Private research only',provenance:'DMI and compiler'};
const history={series_id:series.series_id,source_cutoff:'2024-12-29',unit:'INR/quintal',points:[{week:'2024-12-29',price:2500,reporting_days:5}]};

describe('M06 qualification-aware price forecasting',()=>{
  beforeEach(()=>{vi.resetAllMocks();});
  it('displays observed data without publishing unqualified forecasts',async()=>{
    get.mockImplementation((url:string)=>Promise.resolve({data:url.endsWith('/metadata')?metadata:url.endsWith('/support')?{series:[series],forecast_support:{}}:history}));
    render(<PriceForecasting/>);
    expect(await screen.findByRole('heading',{name:'Forecast unavailable'})).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Commodity'),{target:{value:'Wheat'}});
    fireEvent.change(screen.getByLabelText('Market, variety and grade'),{target:{value:series.series_id}});
    expect(await screen.findByRole('img',{name:/Observed weekly/})).toBeInTheDocument();
    expect(screen.queryByRole('button',{name:/View historical forecast/})).not.toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });
  it('keeps forecasts unavailable even if support metadata contains stale horizons',async()=>{
    get.mockImplementation((url:string)=>Promise.resolve({data:url.endsWith('/metadata')?metadata:url.endsWith('/support')?{series:[series],forecast_support:{[series.series_id]:[7,14,28]}}:history}));
    render(<PriceForecasting/>);
    await screen.findByRole('heading',{name:'Forecast unavailable'});
    fireEvent.change(screen.getByLabelText('Commodity'),{target:{value:'Wheat'}});
    fireEvent.change(screen.getByLabelText('Market, variety and grade'),{target:{value:series.series_id}});
    expect(screen.queryByRole('button',{name:/View historical forecast/})).not.toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
    expect(screen.queryByLabelText('Forecast result')).not.toBeInTheDocument();
  });
  it('requests only supported exact series and horizon, labels historical snapshot',async()=>{
    get.mockImplementation((url:string)=>Promise.resolve({data:url.endsWith('/metadata')?{...metadata,forecast_status:'qualified_private_historical_snapshot',forecast_cutoff:'2025-12-28'}:url.endsWith('/support')?{series:[series],forecast_support:{[series.series_id]:[14]}}:history}));
    post.mockResolvedValue({data:{series_id:series.series_id,horizon_days:14,forecast_price:2510,unit:'INR/quintal',origin:'2026-01-04',target_week:'2026-01-18',last_observation_week:'2025-12-28',candidate:'last_observed',model_version:'2.0.0-research',limitations:'Historical snapshot'}});
    render(<PriceForecasting/>);
    await screen.findByRole('heading',{name:'Qualified historical research snapshot'});
    fireEvent.change(screen.getByLabelText('Commodity'),{target:{value:'Wheat'}});
    fireEvent.change(screen.getByLabelText('Market, variety and grade'),{target:{value:series.series_id}});
    const button=screen.getByRole('button',{name:/View historical forecast/});expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Forecast horizon'),{target:{value:'14'}});
    fireEvent.click(button);
    expect(await screen.findByText('2510.00 INR/quintal')).toBeInTheDocument();
    expect(post).toHaveBeenCalledWith('/api/v1/price-forecasting',{series_id:series.series_id,horizon_days:14},expect.objectContaining({signal:expect.any(AbortSignal)}));
    fireEvent.change(screen.getByLabelText('Forecast horizon'),{target:{value:'28'}});
    expect(screen.queryByText('2510.00 INR/quintal')).not.toBeInTheDocument();
  });
  it('handles unavailable service without fabricated history or values',async()=>{
    get.mockRejectedValue(new Error('offline'));
    render(<PriceForecasting/>);
    expect(await screen.findByText('Service unavailable')).toBeInTheDocument();
    await waitFor(()=>expect(screen.queryByRole('img')).not.toBeInTheDocument());
    expect(post).not.toHaveBeenCalled();
  });
});
