import { StrictMode } from 'react';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import DiseaseDetection, { diseaseMarkers } from './DiseaseDetection';
import type { PredictionRecord } from '../../types/field';
import { formatDateTime } from '../../utils/format';

const mocks = vi.hoisted(() => ({ predict: vi.fn(), listFields: vi.fn(), getField: vi.fn(), listPredictions: vi.fn(), search: vi.fn(), map: vi.fn(), diseaseObservations: vi.fn() }));
vi.mock('../../services/diseaseService', () => ({ diseaseService: { predict: mocks.predict } }));
vi.mock('../../services/fieldService', () => ({ fieldService: mocks }));
vi.mock('../../services/mapService', () => ({ mapService: mocks }));
vi.mock('../../services/adminService', () => ({ knowledgeService: { search: mocks.search } }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Service unavailable' }));
vi.mock('../../components/maps/MapContainer', () => ({ default: (props: {onMapClick?: (lat:number,lng:number)=>void}) => {
  mocks.map(props);
  return <div>Map preview{props.onMapClick && <button type="button" onClick={()=>props.onMapClick?.(23.0005,77.0005)}>Choose test map point</button>}</div>;
} }));
const label = { class_index: 0, class_label: 'Apple___healthy', crop: 'Apple', disease: 'healthy', healthy: true, confidence: 0.8 };
const result = { model_version: '1.0.0-candidate', prediction: label, top_k: [label], confidence_calibrated: false, limitations: ['Not field-validated'], gradcam: null };
const record: PredictionRecord = { id:'r1', field_id:null, module_id:'M03', prediction_type:'disease_detection', model_version:'1.0.0-candidate', input_snapshot:{ latitude:23, longitude:77 }, result:{prediction:label}, confidence:.8, limitation:'Not field-validated', created_at:'2026-12-28T00:00:00Z' };
const renderPage = () => render(<MemoryRouter><DiseaseDetection/></MemoryRouter>);
const choose = (file: File) => fireEvent.change(screen.getByLabelText('Choose or replace leaf image'), { target: { files:[file] } });
function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
type HistoryPage = { items: PredictionRecord[]; pages: number };
const field = { id: 'field-1', name: 'North field', geometry: { type: 'Point', coordinates: [77, 23] } };
const historyRecord = (latitude: number) => ({ ...record, input_snapshot: { latitude, longitude: 77 } });
describe('Disease detection', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    Object.defineProperty(URL,'createObjectURL',{ configurable:true, value:vi.fn(()=> 'blob:preview') });
    Object.defineProperty(URL,'revokeObjectURL',{ configurable:true, value:vi.fn() });
    mocks.listFields.mockResolvedValue({items:[]}); mocks.listPredictions.mockResolvedValue({items:[],pages:1});
    mocks.predict.mockResolvedValue({result,recordId:'r1',historyStatus:'saved'});
    mocks.search.mockResolvedValue({sufficient_evidence:false,passages:[]});
    mocks.diseaseObservations.mockResolvedValue({items:[record],pages:2,total:101});
  });
  it('browses saved geotags from a separate bounded map page', async () => {
    renderPage(); await screen.findByText('No disease observations saved yet.');
    fireEvent.click(screen.getByRole('button',{name:'Open observation map'}));
    fireEvent.click(screen.getByRole('button',{name:'Browse all saved geotags'}));
    await screen.findByText(/101 saved geotags/);
    expect(mocks.diseaseObservations).toHaveBeenCalledWith('',1,expect.any(AbortSignal));
    fireEvent.click(screen.getByRole('button',{name:'Next map page'}));
    await waitFor(()=>expect(mocks.diseaseObservations).toHaveBeenCalledWith('',2,expect.any(AbortSignal)));
  });
  it('previews and submits a supported image, displays limitations and searches approved knowledge', async () => {
    renderPage(); await screen.findByText('No disease observations saved yet.');
    const file=new File(['image'],'leaf.png',{type:'image/png'}); choose(file);
    expect(await screen.findByAltText('Selected leaf preview')).toHaveAttribute('src','blob:preview');
    fireEvent.click(screen.getByRole('button',{name:'Analyze leaf'}));
    expect(await screen.findByText('Apple \u2013 healthy',{selector:'h3'})).toBeInTheDocument();
    expect(screen.getByText(/80.0% \(uncalibrated/)).toBeInTheDocument();
    expect(screen.getByText(/Saved to your prediction history/)).toBeInTheDocument();
    expect(mocks.predict).toHaveBeenCalledWith(file,'',null,true,expect.any(Function));
    fireEvent.click(screen.getByRole('button',{name:'Find approved crop and disease information'}));
    expect(await screen.findByText('No sufficient approved evidence for this search.')).toBeInTheDocument();
  });
  it('rejects unsupported images, supports replacement, and reports unsaved history', async () => {
    renderPage(); await screen.findByText('No disease observations saved yet.');
    choose(new File(['x'],'document.pdf',{type:'application/pdf'}));
    expect(screen.getByRole('alert')).toHaveTextContent('Choose a nonempty JPEG');
    choose(new File(['x'],'leaf.jpg',{type:'image/jpeg'}));
    choose(new File(['y'],'new.png',{type:'image/png'}));
    mocks.predict.mockResolvedValue({result,historyStatus:'not_saved'});
    fireEvent.click(screen.getByRole('button',{name:'Analyze leaf'}));
    expect(await screen.findByText('Prediction completed, but was not saved to history.')).toBeInTheDocument();
    expect(URL.revokeObjectURL).toHaveBeenCalled();
  });
  it('requires explicit valid coordinates, preserves history, and shows API errors', async () => {
    mocks.listPredictions.mockResolvedValue({items:[record],pages:1}); renderPage();
    await screen.findByText('Observation: 23.00000, 77.00000');
    choose(new File(['x'],'leaf.png',{type:'image/png'}));
    fireEvent.click(screen.getByLabelText('Save an observation location (optional)'));
    fireEvent.change(screen.getByLabelText('Latitude'),{target:{value:'23'}});
    fireEvent.change(screen.getByLabelText('Longitude'),{target:{value:'77'}});
    mocks.predict.mockRejectedValue(new Error('unavailable'));
    fireEvent.click(screen.getByRole('button',{name:'Analyze leaf'}));
    await waitFor(()=>expect(mocks.predict).toHaveBeenCalledWith(expect.any(File),'',[23,77],true,expect.any(Function)));
    expect(await screen.findByRole('alert')).toHaveTextContent('Service unavailable');
    expect(diseaseMarkers([record,{...record,id:'r2',module_id:'M01'},{...record,id:'r3',input_snapshot:{}}])).toEqual([{id:'r1',lat:23,lng:77,label:'Apple \u2013 healthy',details:{confidence:'80.0% (uncalibrated)',observedAt:formatDateTime(record.created_at)}}]);
  });

  it('extracts only valid WGS84 geotags in the active field, including explicitly saved zero values', () => {
    const owned = {...record, field_id:field.id};
    const items = [owned, {...owned,id:'zero',input_snapshot:{latitude:0,longitude:0}},
      {...owned,id:'invalid-lat',input_snapshot:{latitude:91,longitude:77}},
      {...owned,id:'invalid-lng',input_snapshot:{latitude:23,longitude:181}},
      {...owned,id:'string',input_snapshot:{latitude:'23',longitude:77}},
      {...owned,id:'missing',input_snapshot:{latitude:null,longitude:null}},
      {...owned,id:'infinite',input_snapshot:{latitude:23,longitude:Infinity}},
      {...owned,id:'other-field',field_id:'field-2'}, {...record,id:'unassigned'}];
    expect(diseaseMarkers(items,field.id).map(({id,lat,lng})=>({id,lat,lng}))).toEqual([{id:'r1',lat:23,lng:77},{id:'zero',lat:0,lng:0}]);
    expect(diseaseMarkers(items).map(marker=>marker.id)).toEqual(['r1','zero','other-field','unassigned']);
  });

  it('shows an explicit empty state and does not render a substitute marker for an untagged record', async () => {
    mocks.listPredictions.mockResolvedValue({items:[{...record,input_snapshot:{latitude:null,longitude:null}}],pages:1});
    renderPage();
    expect(await screen.findByText(/No geotagged disease observations on this history page/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button',{name:'Open observation map'}));
    expect(mocks.map).not.toHaveBeenCalled();
    expect(screen.queryByText('Map preview')).not.toBeInTheDocument();
  });

  it('renders saved observations that arrive after opening the map and prioritizes their viewport', async () => {
    const pending = deferred<HistoryPage>();
    mocks.listPredictions.mockReturnValueOnce(pending.promise);
    renderPage();
    fireEvent.click(screen.getByRole('button',{name:'Open observation map'}));
    expect(mocks.map).not.toHaveBeenCalled();
    await act(async()=>{pending.resolve({items:[record],pages:1});});
    expect(screen.getByText('Map preview')).toBeInTheDocument();
    expect(mocks.map).toHaveBeenLastCalledWith(expect.objectContaining({center:[23,77],zoom:15,observationViewport:true,markers:diseaseMarkers([record])}));
  });

  it('submits explicit map coordinates in latitude-longitude order and refreshes the saved marker without a duplicate draft', async () => {
    const saved = {...record,input_snapshot:{latitude:23.0005,longitude:77.0005}};
    mocks.listPredictions.mockResolvedValueOnce({items:[],pages:1}).mockResolvedValueOnce({items:[saved],pages:1});
    renderPage();
    await screen.findByText('No disease observations saved yet.');
    choose(new File(['x'],'leaf.png',{type:'image/png'}));
    fireEvent.click(screen.getByLabelText('Save an observation location (optional)'));
    fireEvent.click(screen.getByRole('button',{name:'Open observation map'}));
    fireEvent.click(screen.getByRole('button',{name:'Choose test map point'}));
    expect(screen.getByLabelText('Latitude')).toHaveValue(23.0005);
    expect(screen.getByLabelText('Longitude')).toHaveValue(77.0005);
    fireEvent.click(screen.getByRole('button',{name:'Analyze leaf'}));
    await screen.findByText('Observation: 23.00050, 77.00050');
    expect(mocks.predict).toHaveBeenCalledWith(expect.any(File),'',[23.0005,77.0005],true,expect.any(Function));
    expect(mocks.map).toHaveBeenLastCalledWith(expect.objectContaining({center:[23.0005,77.0005],markers:diseaseMarkers([saved]),selectedPosition:null}));
  });

  it('ignores an older history response after changing the field, even if cancellation is ignored', async () => {
    const old = deferred<HistoryPage>();
    mocks.listFields.mockResolvedValue({items:[field]});
    mocks.getField.mockResolvedValue(field);
    mocks.listPredictions.mockReturnValueOnce(old.promise).mockResolvedValueOnce({items:[historyRecord(24)],pages:1});
    renderPage();
    await screen.findByRole('option', {name:'North field'});
    const oldSignal = mocks.listPredictions.mock.calls[0][1] as AbortSignal;
    fireEvent.change(screen.getByLabelText('Save to field (optional)'), {target:{value:field.id}});
    expect(await screen.findByText('Observation: 24.00000, 77.00000')).toBeInTheDocument();
    expect(oldSignal.aborted).toBe(true);
    expect(mocks.listPredictions).toHaveBeenLastCalledWith({module_id:'M03',field_id:field.id,page:1,page_size:20},expect.any(AbortSignal));
    await act(async () => { old.resolve({items:[record],pages:9}); });
    expect(screen.queryByText('Observation: 23.00000, 77.00000')).not.toBeInTheDocument();
    expect(screen.getByText('Observation: 24.00000, 77.00000')).toBeInTheDocument();
    expect(screen.getByRole('button', {name:'Next'})).toBeDisabled();
  });

  it('ignores stale errors and finally blocks while a newer history request is loading', async () => {
    const old = deferred<HistoryPage>();
    const current = deferred<HistoryPage>();
    mocks.listFields.mockResolvedValue({items:[field]});
    mocks.getField.mockResolvedValue(field);
    mocks.listPredictions.mockReturnValueOnce(old.promise).mockReturnValueOnce(current.promise);
    renderPage();
    await screen.findByRole('option', {name:'North field'});
    fireEvent.change(screen.getByLabelText('Save to field (optional)'), {target:{value:field.id}});
    await act(async () => { old.reject(new Error('stale error')); });
    expect(screen.getByRole('status')).toHaveTextContent('Loading disease history\u2026');
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    await act(async () => { current.resolve({items:[record],pages:1}); });
    expect(screen.getByText('Observation: 23.00000, 77.00000')).toBeInTheDocument();
  });

  it('aborts the replayed history request in Strict Mode and the active request on unmount', async () => {
    const first = deferred<HistoryPage>();
    const second = deferred<HistoryPage>();
    mocks.listPredictions.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
    const {unmount} = render(<StrictMode><MemoryRouter><DiseaseDetection/></MemoryRouter></StrictMode>);
    expect(mocks.listPredictions).toHaveBeenCalledTimes(2);
    const firstSignal = mocks.listPredictions.mock.calls[0][1] as AbortSignal;
    const secondSignal = mocks.listPredictions.mock.calls[1][1] as AbortSignal;
    expect(firstSignal.aborted).toBe(true);
    expect(secondSignal.aborted).toBe(false);
    await act(async () => { first.resolve({items:[record],pages:3}); });
    expect(screen.getByRole('status')).toHaveTextContent('Loading disease history\u2026');
    unmount();
    expect(secondSignal.aborted).toBe(true);
    await act(async () => { second.resolve({items:[record],pages:1}); });
    expect(mocks.listPredictions).toHaveBeenCalledTimes(2);
  });

  it('refreshes page one after prediction even if the user changed history pages during inference', async () => {
    const prediction = deferred<{result:typeof result; recordId:string; historyStatus:string}>();
    const secondPage = deferred<HistoryPage>();
    mocks.predict.mockReturnValueOnce(prediction.promise);
    mocks.listPredictions.mockResolvedValueOnce({items:[record],pages:2})
      .mockReturnValueOnce(secondPage.promise).mockResolvedValueOnce({items:[historyRecord(25)],pages:2});
    renderPage();
    await screen.findByText('Observation: 23.00000, 77.00000');
    choose(new File(['x'],'leaf.png',{type:'image/png'}));
    fireEvent.click(screen.getByRole('button',{name:'Analyze leaf'}));
    fireEvent.click(screen.getByRole('button',{name:'Next'}));
    const pageTwoSignal = mocks.listPredictions.mock.calls[1][1] as AbortSignal;
    await act(async () => { prediction.resolve({result,recordId:'r1',historyStatus:'saved'}); });
    expect(await screen.findByText('Observation: 25.00000, 77.00000')).toBeInTheDocument();
    expect(pageTwoSignal.aborted).toBe(true);
    expect(mocks.listPredictions).toHaveBeenLastCalledWith({module_id:'M03',field_id:undefined,page:1,page_size:20},expect.any(AbortSignal));
    await act(async () => { secondPage.resolve({items:[historyRecord(26)],pages:2}); });
    expect(screen.queryByText('Observation: 26.00000, 77.00000')).not.toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Previous'})).toBeDisabled();
  });

  it('retries the current history after an error and does not refresh after an unmounted prediction', async () => {
    const prediction = deferred<{result:typeof result; recordId:string; historyStatus:string}>();
    mocks.listPredictions.mockRejectedValueOnce(new Error('current error')).mockResolvedValueOnce({items:[],pages:1});
    mocks.predict.mockReturnValueOnce(prediction.promise);
    const {unmount} = renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent('Service unavailable');
    fireEvent.click(screen.getByRole('button', {name:'Try again'}));
    await screen.findByText('No disease observations saved yet.');
    choose(new File(['x'],'leaf.png',{type:'image/png'}));
    fireEvent.click(screen.getByRole('button',{name:'Analyze leaf'}));
    const progress = mocks.predict.mock.calls[0][4] as (value:number) => void;
    unmount();
    await act(async () => { progress(100); prediction.resolve({result,recordId:'r1',historyStatus:'saved'}); });
    expect(mocks.listPredictions).toHaveBeenCalledTimes(2);
  });
});
