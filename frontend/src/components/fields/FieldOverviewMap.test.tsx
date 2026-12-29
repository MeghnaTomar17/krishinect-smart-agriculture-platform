import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi } from 'vitest';
import FieldOverviewMap, { fieldCenter } from './FieldOverviewMap';
import type { Field } from '../../types/field';
import { formatArea } from '../../utils/format';

vi.mock('../maps/MapContainer', () => ({default: ()=><div>Provider map loaded</div>}));
const field: Field={id:'existing',farm_id:null,name:'North field',notes:null,geometry:{type:'Polygon',coordinates:[[[73,18],[74,18],[74,19],[73,18]]]},area_sq_m:12000,area_hectares:1.2,area_source:'boundary',revision:1,updated_at:'2026-01-01T00:00:00Z',archived_at:null};

describe('owner field preview',()=>{
  it('preserves longitude-first GeoJSON and only loads a map after explicit action',async()=>{
    expect(fieldCenter(field)).toEqual([18,73]);
    render(<MemoryRouter><FieldOverviewMap fields={[field]} total={1} loading={false} selectedId={field.id} onSelect={vi.fn()}/></MemoryRouter>);
    expect(screen.queryByText('Provider map loaded')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button',{name:'Show field map preview'}));
    expect(await screen.findByText('Provider map loaded')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button',{name:'Hide preview'}));
    expect(screen.queryByText('Provider map loaded')).not.toBeInTheDocument();
  });
  it('does not fabricate a field or map location when there are no records',()=>{
    render(<MemoryRouter><FieldOverviewMap fields={[]} total={0} loading={false} selectedId="" onSelect={vi.fn()}/></MemoryRouter>);
    expect(screen.getByRole('heading',{name:'Start with your first field.'})).toBeInTheDocument();
    expect(screen.queryByRole('button',{name:'Show field map preview'})).not.toBeInTheDocument();
    expect(fieldCenter({...field,geometry:{type:'Point',coordinates:[181,18]}})).toBeNull();
  });
  it('shows hectares first and the existing acre and square-metre values separately, without a silent conversion change',()=>{
    const large = {...field,area_sq_m:123456789,area_hectares:12345.6789};
    const [ha, acres, metres]=formatArea(large.area_sq_m,large.area_hectares).split(' · ');
    render(<MemoryRouter><FieldOverviewMap fields={[large]} total={1} loading={false} selectedId={large.id} onSelect={vi.fn()}/></MemoryRouter>);
    expect(screen.getByText(ha)).toHaveClass('terrain-measure-primary');
    expect(screen.getByText(acres)).toHaveClass('terrain-measure-secondary');
    expect(screen.getByText(metres)).toHaveClass('terrain-measure-secondary');
    expect(screen.getByText(/No preview is loaded automatically/)).toBeInTheDocument();
  });
});
