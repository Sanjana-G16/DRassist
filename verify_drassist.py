import os, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / 'backend'))
os.environ['MONGODB_URI'] = 'mongomock://localhost'
os.environ['MONGODB_DATABASE'] = 'drassist_test'
os.environ['UPLOAD_DIR'] = str(Path.cwd() / 'uploads_test')
os.environ['REPORT_DIR'] = str(Path.cwd() / 'generated_reports_test')
os.environ['SEED_DEMO_USERS'] = 'true'
from fastapi.testclient import TestClient
from app.main import app
from app.config import get_settings

client = TestClient(app)
print('HEALTH', client.get('/api/health').status_code, client.get('/api/health').json())
print('LOGIN', client.post('/api/auth/login', json={'username':'worker','password':'worker123'}).status_code, client.post('/api/auth/login', json={'username':'worker','password':'worker123'}).json())
patient = client.post('/api/patients', json={'name':'Check Patient','age':55,'gender':'male','location':'Test PHC'})
print('PATIENT', patient.status_code, patient.json())
patient_id = patient.json()['patient_id']
sample = next((p for p in (Path.cwd()/'dataset'/'train'/'0').glob('*') if p.suffix.lower() in {'.jpg','.jpeg','.png'}), None)
assert sample is not None, 'No dataset image found'
raw = sample.read_bytes(); mime = 'image/png' if sample.suffix.lower()=='.png' else 'image/jpeg'
upload = client.post('/api/screenings/upload', data={'patient_id': patient_id}, files={'file': (sample.name, raw, mime)})
print('UPLOAD', upload.status_code, upload.json())
sid = upload.json()['screening_id']
analyze = client.post(f'/api/screenings/{sid}/analyze')
print('ANALYZE', analyze.status_code, analyze.json())
body = analyze.json(); history = client.get(f'/api/patients/{patient_id}/history')
print('HISTORY', history.status_code, history.json())
if body.get('prediction') is not None:
    review = client.post(f'/api/screenings/{sid}/doctor-review', json={'reviewer':'Dr Demo','reviewed_grade':1,'comments':'Verified in test','status':'REVIEWED'})
    print('REVIEW', review.status_code, review.json())
    report = client.get(f'/api/screenings/{sid}/report')
    print('REPORT', report.status_code, report.headers.get('content-type'), report.content[:8])
else:
    print('QUALITY_REJECTED_NO_MODEL_CHECK')
print('STATS', client.get('/api/stats').status_code, client.get('/api/stats').json())
print('QUEUE', client.get('/api/reviews/queue').status_code, client.get('/api/reviews/queue').json())
print('MODEL_PATH_EXISTS', get_settings().model_file.exists())
