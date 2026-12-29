import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import KnowledgeManagement from './KnowledgeManagement';
import MarketDataManagement from './MarketDataManagement';

const mocks = vi.hoisted(() => ({documents: vi.fn(), importKnowledge: vi.fn(), removeKnowledge: vi.fn(), importMarketExport: vi.fn(), marketSyncStatus: vi.fn(), synchronizeMarkets: vi.fn()}));
vi.mock('../../services/adminService', () => ({adminService: mocks}));
vi.mock('../../services/api', () => ({getErrorMessage: () => 'Service unavailable'}));
vi.mock('../../components/mandi/NearbyMarkets', () => ({SourceStatus: () => <p>Source status</p>}));

describe('Admin data management', () => {
  beforeEach(() => { vi.resetAllMocks(); mocks.documents.mockResolvedValue({items:[],page:1,pages:0,total:0,page_size:20}); mocks.marketSyncStatus.mockResolvedValue({enabled:false,can_attempt:false,status:'not_run',last_success_at:null,next_attempt_at:null}); });
  it('requires permission confirmation and sends the approved source metadata', async () => {
    mocks.importKnowledge.mockResolvedValue({chunks:2});
    render(<KnowledgeManagement/>);
    await screen.findByText('No indexed sources');
    const values = {'Stable source key':'reference-test','Source title':'Reference','Publisher':'Publisher','Licence or permission':'Permission','Category key':'crop-practices','Source verified on':'2026-12-28','Approved source text (Markdown or plain text)':'Reviewed source text','Reason for import or correction':'Reviewed source'};
    for (const [label, value] of Object.entries(values)) fireEvent.change(screen.getByLabelText(label), {target:{value}});
    const submit = screen.getByRole('button',{name:'Index source'});
    expect(submit).toBeDisabled();
    fireEvent.click(screen.getByRole('checkbox')); fireEvent.click(submit);
    expect(await screen.findByText('Source indexed: 2 passages.')).toBeInTheDocument();
    expect(mocks.importKnowledge).toHaveBeenCalledWith(expect.objectContaining({source_key:'reference-test',permissions_confirmed:true,text:'Reviewed source text'}));
  });
  it('requires an explicit unit and confirmed official market file', async () => {
    mocks.importMarketExport.mockResolvedValue({inserted_count:1,updated_count:0,unchanged_count:0,rejected_count:0,latest_observation:'2025-12-01',rejections:[]});
    render(<MarketDataManagement/>);
    const file = new File(['test CSV'],'export.csv',{type:'text/csv'});
    Object.defineProperty(file,'text',{value:async ()=>'test CSV'});
    await userEvent.setup().upload(screen.getByLabelText('Official CSV export (up to 500 KB)'),file);
    fireEvent.change(screen.getByLabelText('Import reason'),{target:{value:'Verified export'}});
    const submit=screen.getByRole('button',{name:'Import observations'});
    expect(submit).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Confirmed source price unit'),{target:{value:'quintal'}});
    fireEvent.click(screen.getByRole('checkbox'));
    expect(submit).toBeEnabled();
    // jsdom's file-input constraint validation is not equivalent to browser upload validation.
    fireEvent.submit(submit.closest('form')!);
    await waitFor(()=>expect(mocks.importMarketExport).toHaveBeenCalledWith({csv_text:'test CSV',unit:'quintal',reason:'Verified export',permissions_confirmed:true}));
    expect(await screen.findByText(/1 inserted/)).toBeInTheDocument();
  });
  it('requires enabled synchronization and a reason, and refreshes status after the job', async () => {
    mocks.marketSyncStatus.mockResolvedValue({enabled:true,can_attempt:true,status:'not_run',last_success_at:null,next_attempt_at:null});
    mocks.synchronizeMarkets.mockResolvedValue({enabled:true,can_attempt:true,status:'succeeded',last_success_at:'2026-12-29T14:30:00Z',next_attempt_at:null});
    render(<MarketDataManagement/>);
    await screen.findByText(/not run/);
    const button = screen.getByRole('button',{name:'Synchronize official prices'});
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Synchronization reason'),{target:{value:'Daily source check'}});
    expect(button).toBeEnabled();
    fireEvent.click(button);
    await waitFor(()=>expect(mocks.synchronizeMarkets).toHaveBeenCalledWith('Daily source check'));
    await waitFor(()=>expect(mocks.marketSyncStatus).toHaveBeenCalledTimes(2));
  });
});
