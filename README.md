# AutoAssist

Emergency bike repair web application that automatically assigns the nearest available mechanic to a rider whose bike has broken down.

## Technology Stack

- **Frontend:** HTML5, CSS3, Bootstrap 5, JavaScript
- **Backend:** Python Flask
- **Database:** MySQL
- **Maps:** Leaflet + OpenStreetMap (free)
- **Authentication:** Flask Sessions with Mobile OTP

## Features

- Responsive landing page
- User & Mechanic registration/login with mobile OTP verification
- Admin login and dashboard
- User dashboard with emergency repair requests
- Nearest mechanic allocation (Haversine distance algorithm)
- Live request tracking with map
- Service history and feedback
- Admin reports and analytics

## Project Structure

```
AutoAssist/
├── app.py                  # Main Flask application
├── config.py               # Configuration settings
├── extensions.py           # MySQL extension
├── utils.py                # OTP & distance helpers
├── requirements.txt        # Python dependencies
├── database/
│   └── autoassist.sql      # Database schema & sample data
├── routes/
│   ├── auth.py             # Login, register, OTP
│   ├── user.py             # User dashboard & requests
│   ├── mechanic.py         # Mechanic dashboard
│   └── admin.py            # Admin dashboard & reports
├── static/
│   ├── css/style.css
│   └── js/                 # map.js, tracking.js, main.js
├── templates/              # HTML templates
└── uploads/                # File uploads folder
```

## Setup Instructions

### 1. Prerequisites

- Python 3.10+
- MySQL 8.0+
- pip

### 2. Install Dependencies

```bash
cd AutoAssist
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Database

1. Start MySQL server
2. Update credentials in `config.py` or create `.env` from `.env.example`
3. Import the database:

```bash
mysql -u root -p < database/autoassist.sql
```

### 4. Run the Application

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## Default Login Credentials

| Role     | Login Method | Credentials              |
|----------|-------------|--------------------------|
| User     | Password    | Phone: `9876543210` / `user123` |
| Mechanic | Password    | Phone: `9999999999` / `mechanic123` |
| Admin    | Password    | Username: `admin` / `admin123` |

## OTP Verification (Demo Mode)

During registration and OTP login, the 6-digit OTP is displayed in a flash message on screen (demo mode). In production, integrate an SMS gateway like Twilio or MSG91 and set `DEMO_OTP_DISPLAY = False` in `config.py`.

## Testing the Application

1. **Landing Page:** Visit `/` — verify responsive design
2. **User Registration:** Register with a new phone number, verify OTP
3. **Request Repair:** Login as user → Request Mechanic → allow GPS → submit
4. **Mechanic:** Login as mechanic → Set GPS location → view/accept jobs
5. **Tracking:** User can track request status on live map
6. **Admin:** Login at `/admin/login` → view stats and reports

## Common Errors & Fixes

| Error | Fix |
|-------|-----|
| `Access denied for user 'root'@'localhost'` | Update MySQL password in `config.py` |
| `Can't connect to MySQL server` | Start MySQL service |
| `ModuleNotFoundError: No module named 'MySQLdb'` | Run `pip install mysqlclient` (may need Visual C++ build tools on Windows) |
| Location not detected | Allow browser location permission or click on map |
| No mechanic assigned | Ensure mechanic has set GPS location and availability is "Available" |

## Deployment Notes

- Set `SECRET_KEY` via environment variable
- Use `gunicorn` or `waitress` as WSGI server
- Configure MySQL with production credentials
- Enable HTTPS for geolocation API
- Integrate real SMS OTP provider

## License

Educational project — free to use and modify.
