"""Owner-scoped M03 history/geometry in the guarded disposable integration suite."""
import io
import pytest
from PIL import Image
from app.main import app
from app.routers.disease_detection import get_disease_client
from app.ai_modules.disease_detection.class_contract import CLASSES
from app.schemas.disease_detection import DiseaseResponse, LIMITATIONS
from tests.helpers import square

API='/api/v1'

class Stub:
    calls=0
    async def predict(self,*args):
        Stub.calls+=1
        ranked=[dict(class_index=i,class_label=CLASSES[i][0],crop=CLASSES[i][1],disease=CLASSES[i][2],healthy=CLASSES[i][3],confidence=v) for i,v in enumerate([.7,.2,.1])]
        return DiseaseResponse(model_version='1.0.0-candidate',prediction=ranked[0],top_k=ranked,confidence_calibrated=False,limitations=LIMITATIONS,gradcam=None)

@pytest.fixture
def stub():
    Stub.calls=0;app.dependency_overrides[get_disease_client]=Stub
    yield Stub
    app.dependency_overrides.pop(get_disease_client,None)


def leaf():
    b=io.BytesIO();Image.new('RGB',(10,10)).save(b,format='PNG');return {'file':('leaf.png',b.getvalue(),'image/png')}


@pytest.mark.asyncio
async def test_field_geotag_and_owner_history(client,farmer_auth,second_farmer_auth,stub):
    owner,other=farmer_auth['headers'],second_farmer_auth['headers']
    field=(await client.post(f'{API}/fields',headers=owner,json={'name':'Disease observation test','geometry':square()}));assert field.status_code==201
    fid=field.json()['id']; data={'field_id':fid,'latitude':'23.0005','longitude':'77.0005'}
    response=await client.post(f'{API}/disease-detection?include_gradcam=false',headers=owner,files=leaf(),data=data)
    assert response.status_code==200 and response.headers['X-Prediction-History-Status']=='saved'
    rid=response.headers['X-Prediction-Record-Id'];r=(await client.get(f'{API}/predictions/{rid}',headers=owner)).json();assert r['module_id']=='M03' and r['field_id']==fid and r['confidence']==.7 and r['input_snapshot']['latitude']==23.0005 and 'gradcam' not in r['result']
    assert (await client.get(f'{API}/predictions/{rid}',headers=other)).status_code==404
    assert (await client.get(f'{API}/predictions',params={'field_id':fid,'module_id':'M03'},headers=other)).status_code==404
    assert any(item['id']==rid for item in (await client.get(f'{API}/fields/{fid}/timeline',headers=owner)).json()['items'])
    response=await client.post(f'{API}/disease-detection?include_gradcam=false',headers=other,files=leaf(),data=data);assert response.status_code==404
    response=await client.post(f'{API}/disease-detection?include_gradcam=false',headers=owner,files=leaf(),data={**data,'longitude':'78'});assert response.status_code==422 and stub.calls==1


@pytest.mark.asyncio
async def test_unassigned_and_point_field(client,farmer_auth,stub):
    owner=farmer_auth['headers']; field=await client.post(f'{API}/fields',headers=owner,json={'name':'Point observation test','geometry':{'type':'Point','coordinates':[77,23]}});assert field.status_code==201
    data={'latitude':'23','longitude':'77'}
    rejected=await client.post(f'{API}/disease-detection?include_gradcam=false',headers=owner,files=leaf(),data={**data,'field_id':field.json()['id']});assert rejected.status_code==422 and stub.calls==0
    r=await client.post(f'{API}/disease-detection?include_gradcam=false',headers=owner,files=leaf(),data=data);assert r.status_code==200 and r.headers['X-Prediction-History-Status']=='saved'
    row=(await client.get(f'{API}/predictions/{r.headers["X-Prediction-Record-Id"]}',headers=owner)).json();assert row['field_id'] is None and row['input_snapshot']['longitude']==77
