# Telemedicine Platform (PY-HC-005)

Django + MySQL telemedicine web application (`D:\telemedicine`) featuring appointments, WebRTC video consultations (with screen sharing and in-call chat), prescriptions & prescription items, health metrics tracking, and secure messaging.

## Local Setup & Run
```powershell
cd D:\telemedicine
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py runserver