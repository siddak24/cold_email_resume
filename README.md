# Cold Email Resume App

A FastAPI-based application for sending personalized cold emails with AI-tailored resumes. The app uses Large Language Models (LLMs) to customize resumes based on job requirements and company information, then sends them as PDF attachments via email.

## Features

- **Resume Upload & Management**: Upload and store resume files (DOCX, PDF, TXT)
- **Recipient Management**: Add and manage email recipients with company and job details
- **AI-Powered Resume Tailoring**: Use LLMs to customize resumes for specific job applications
- **Bulk Email Sending**: Send personalized emails to multiple recipients simultaneously
- **Web UI**: Simple web interface for composing and sending bulk emails
- **PDF Generation**: Convert tailored resumes to PDF format for professional attachments
- **Email Tracking**: Record sent emails and track delivery status
- **Asynchronous Processing**: Redis-based queue system for handling bulk operations
- **Database Integration**: MySQL database for persistent data storage

## Tech Stack

- **Backend**: FastAPI (Python web framework)
- **Database**: MySQL with SQLAlchemy ORM
- **Queue**: Redis with RQ (Redis Queue)
- **AI/ML**: OpenAI API for LLM integration
- **Document Processing**: python-docx, docx2pdf for document manipulation
- **Email**: smtplib for SMTP email sending
- **Containerization**: Docker & Docker Compose
- **Frontend**: HTML/CSS/JavaScript (built-in web UI)

## Prerequisites

- Docker and Docker Compose
- Python 3.8+ (for local development)
- OpenAI API key (for LLM functionality)
- SMTP server credentials (for email sending)

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd cold_email_resume
   ```

2. **Environment Setup**:
   Create a `.env` file in the root directory:
   ```env
   # Database
   MYSQL_ROOT_PASSWORD=rootpassword
   MYSQL_DATABASE=coldemaildb
   MYSQL_USER=appuser
   MYSQL_PASSWORD=apppass

   # Redis
   REDIS_URL=redis://redis:6379

   # OpenAI
   OPENAI_API_KEY=your_openai_api_key_here

   # SMTP Configuration
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your_email@gmail.com
   SMTP_PASS=your_app_password
   SMTP_USE_TLS=true

   # Application
   SECRET_KEY=your_secret_key_here
   DEBUG=true
   ```

3. **Start Services with Docker Compose**:
   ```bash
   docker-compose up --build
   ```

   This will start:
   - MySQL database on port 3306
   - Redis on port 6379
   - FastAPI backend on port 8000

4. **Initialize Database**:
   ```bash
   docker-compose exec backend python -c "from backend.app.database import engine, Base; Base.metadata.create_all(bind=engine)"
   ```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key for LLM functionality | Yes |
| `SMTP_HOST` | SMTP server hostname | Yes |
| `SMTP_PORT` | SMTP server port | Yes |
| `SMTP_USER` | SMTP username/email | Yes |
| `SMTP_PASS` | SMTP password/app password | Yes |
| `SMTP_USE_TLS` | Use TLS for SMTP (true/false) | No |
| `MYSQL_ROOT_PASSWORD` | MySQL root password | Yes |
| `REDIS_URL` | Redis connection URL | No |
| `SECRET_KEY` | Application secret key | Yes |
| `DEBUG` | Enable debug mode (true/false) | No |

## Usage

### Web Interface

1. Open your browser and navigate to `http://localhost:8000/ui`
2. Add recipient email addresses and job details
3. Optionally specify sender information
4. Click "Tailor & Send" to process and send emails

### API Usage

The API provides endpoints for programmatic access:

#### Upload Resume
```bash
curl -X POST "http://localhost:8000/upload_resume" \
  -F "file=@resume.docx"
```

#### Add Recipient
```bash
curl -X POST "http://localhost:8000/recipients" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "recruiter@company.com",
    "name": "John Doe",
    "company": "Tech Corp",
    "job_title": "Software Engineer"
  }'
```

#### Send Single Email
```bash
curl -X POST "http://localhost:8000/send_now" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "recruiter@company.com",
    "company_name": "Tech Corp",
    "job_title": "Software Engineer",
    "job_requirements": "Python, FastAPI, React...",
    "sender_name": "Your Name",
    "sender_email": "you@example.com"
  }'
```

#### Bulk Send
```bash
curl -X POST "http://localhost:8000/send_bulk" \
  -H "Content-Type: application/json" \
  -d '{
    "email_jobs": [
      {
        "email": "recruiter1@company.com",
        "company_name": "Tech Corp",
        "job_title": "Software Engineer",
        "job_requirements": "Python, FastAPI..."
      }
    ],
    "sender_name": "Your Name",
    "sender_email": "you@example.com"
  }'
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload_resume` | Upload a resume file |
| POST | `/recipients` | Add a new recipient |
| POST | `/send_now` | Send a single tailored email |
| POST | `/send_bulk` | Send bulk tailored emails |
| GET | `/ui` | Access the web interface |

## Development

### Local Development Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   pip install -r backend/requirements.txt
   ```

2. **Run database migrations**:
   ```bash
   alembic upgrade head
   ```

3. **Start the application**:
   ```bash
   uvicorn backend.app.main:app --reload
   ```

4. **Access the API docs**:
   Visit `http://localhost:8000/docs` for interactive API documentation

### Project Structure

```
cold_email_resume/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── models.py            # Database models
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── crud.py              # Database operations
│   │   ├── database.py          # Database configuration
│   │   ├── config.py            # Application configuration
│   │   ├── tasks.py             # Background tasks
│   │   ├── api_resume.py        # Resume API endpoints
│   │   ├── utils/
│   │   │   ├── emailer.py       # Email utilities
│   │   │   ├── llm_utils.py     # LLM integration
│   │   │   └── storage.py       # File storage utilities
│   │   └── static_storage/      # File storage directory
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml
├── requirements.txt
├── alembic/                     # Database migrations
├── .env                         # Environment variables
└── README.md
```

### Testing

Run SMTP tests:
```bash
python smtp_test.py
```

Verify database columns:
```bash
python verify_column.py
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This tool is for professional use only. Always respect recipients' preferences and local laws regarding email communications. The authors are not responsible for misuse of this application.
