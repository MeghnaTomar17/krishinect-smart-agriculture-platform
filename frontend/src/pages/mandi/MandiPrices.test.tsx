import { act, fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import MandiPrices from './MandiPrices';

const mocks=vi.hoisted(()=>({getFilters:vi.fn(),getDashboard:vi.fn(),getPrices:vi.fn(),getHistory:vi.fn(),getSources:vi.fn()}));
vi.mock('../../services/mandiService',()=>({mandiService:mocks}));
vi.mock('../../services/api',()=>({getErrorMessage:()=> 'Service unavailable'}));
vi.mock('../../components/mandi/NearbyMarkets',()=>({NearbyMarkets:()=> <section aria-label="Nearby markets"/>,SourceStatus:()=>null}));
const record=(name:string)=>({id:name,price_date:'2026-12-25',crop:{name},state:'State',district:'District',mandi_name:'Market',price_modal:'2500',price_min:'2400',price_max:'2600',unit:'quintal',source:'Source',variety:'Other'});
describe('Mandi price states',()=>{
  beforeEach(()=>{
    vi.resetAllMocks();
    mocks.getFilters.mockResolvedValue({states:['State'],districts:[],crops:[]});
    mocks.getDashboard.mockResolvedValue([]);
  });
  it('does not display a stale response for a previous filter',async()=>{
    let resolveOld!: (value:unknown)=>void;
    mocks.getPrices.mockImplementation((filters:{state?:string})=>filters.state?Promise.resolve({items:[record('Current crop')],pages:1}):new Promise(resolve=>{resolveOld=resolve;}));
    render(<MandiPrices/>);
    await screen.findByRole('option',{name:'State'});
    fireEvent.change(screen.getByLabelText('State'),{target:{value:'State'}});
    expect(await screen.findByText('Current crop')).toBeInTheDocument();
    await act(async()=>resolveOld({items:[record('Old crop')],pages:1}));
    expect(screen.queryByText('Old crop')).not.toBeInTheDocument();
  });
  it('offers retry on service errors instead of claiming an empty result',async()=>{
    mocks.getPrices.mockRejectedValueOnce(new Error('offline')).mockResolvedValue({items:[],pages:1});
    render(<MandiPrices/>);
    expect(await screen.findByRole('alert')).toHaveTextContent('Service unavailable');
    expect(screen.queryByText('No price records match these filters.')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button',{name:'Try again'}));
    expect(await screen.findByText('No price records match these filters.')).toBeInTheDocument();
  });
  it('keeps daily price navigation next to the date and price table, before nearby markets',async()=>{
    mocks.getPrices.mockResolvedValue({items:[record('Wheat')],pages:2});
    mocks.getDashboard.mockResolvedValue([{crop_name:'Wheat',crop_slug:'wheat',state:'State',district:'District',latest_modal:'2500',previous_modal:null,change_percent:null,price_date:'2026-12-25',mandi_name:'Market',variety:'Other',unit:'quintal',source:'Source'}]);
    render(<MandiPrices/>);
    const table = await screen.findByRole('table');
    const pagination = screen.getByText('Page 1 of 2');
    const snapshot = screen.getByRole('heading',{name:'Market snapshot'});
    const nearby = screen.getByRole('region',{name:'Nearby markets'});
    expect(table.compareDocumentPosition(pagination) & Node.DOCUMENT_POSITION_FOLLOWING).not.toBe(0);
    expect(pagination.compareDocumentPosition(snapshot) & Node.DOCUMENT_POSITION_FOLLOWING).not.toBe(0);
    expect(pagination.compareDocumentPosition(nearby) & Node.DOCUMENT_POSITION_FOLLOWING).not.toBe(0);
    expect(screen.getByText('₹2,500')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button',{name:'Next'}));
    expect(await screen.findByText('Page 2 of 2')).toBeInTheDocument();
  });
  it('keeps location and detail controls together and sends unchanged detail filters',async()=>{
    mocks.getPrices.mockResolvedValue({items:[record('Wheat')],pages:1,total:1});
    render(<MandiPrices/>);
    await screen.findByRole('table');
    const filters=screen.getByRole('region',{name:'Price filters'});
    expect(filters).toContainElement(screen.getByLabelText('State'));
    expect(filters).toContainElement(screen.getByLabelText('Market'));
    fireEvent.change(screen.getByLabelText('Market'),{target:{value:'Pune'}});
    fireEvent.change(screen.getByLabelText('Variety'),{target:{value:'Other'}});
    fireEvent.change(screen.getByLabelText('Unit'),{target:{value:'quintal'}});
    fireEvent.change(screen.getByLabelText('From date'),{target:{value:'2026-12-20'}});
    fireEvent.click(screen.getByRole('button',{name:'Apply to records'}));
    await screen.findByRole('table');
    expect(mocks.getPrices).toHaveBeenLastCalledWith(expect.objectContaining({page:1,market:'Pune',variety:'Other',unit:'quintal',from_date:'2026-12-20'}));
  });
  it('refreshes existing observations and reports coverage from the API',async()=>{
    mocks.getFilters.mockResolvedValue({states:['State','Another state'],districts:[],crops:[{id:'wheat',name:'Wheat'}]});
    mocks.getPrices.mockResolvedValueOnce({items:[record('Wheat')],pages:1,total:12}).mockResolvedValueOnce({items:[record('Wheat')],pages:1,total:15});
    render(<MandiPrices/>);
    await screen.findByRole('table');
    expect(screen.getByText('Matching observations').parentElement).toHaveTextContent('12');
    expect(screen.getByLabelText('Commodity')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button',{name:'Refresh records'}));
    await screen.findByText('15');
    expect(mocks.getPrices).toHaveBeenCalledTimes(2);
  });
});
