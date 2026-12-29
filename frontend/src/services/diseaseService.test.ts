import { beforeEach, describe, expect, it, vi } from 'vitest';
import { diseaseService } from './diseaseService';

const post = vi.hoisted(()=>vi.fn());
vi.mock('./api',()=>({api:{post}}));

describe('Disease geotag multipart transport',()=>{
  beforeEach(()=>{post.mockReset();post.mockResolvedValue({data:{},headers:{}});});

  it('sends the explicitly entered latitude and longitude with the linked field',async()=>{
    await diseaseService.predict(new File(['image'],'leaf.png',{type:'image/png'}),'field-1',[23.0005,77.0005],true,vi.fn());
    const [url,body]=post.mock.calls[0] as [string,FormData];
    expect(url).toBe('/api/v1/disease-detection');
    expect(body.get('latitude')).toBe('23.0005');
    expect(body.get('longitude')).toBe('77.0005');
    expect(body.get('field_id')).toBe('field-1');
  });

  it('never substitutes coordinates when the observation is not explicitly geotagged',async()=>{
    await diseaseService.predict(new File(['image'],'leaf.png',{type:'image/png'}),'field-1',null,false,vi.fn());
    const body=post.mock.calls[0][1] as FormData;
    expect(body.has('latitude')).toBe(false);
    expect(body.has('longitude')).toBe(false);
    expect(body.get('field_id')).toBe('field-1');
  });
});
