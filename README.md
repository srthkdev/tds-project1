# LLM App Deployment System

A Python FastAPI application that receives task requests, uses LLM to generate web applications, and deploys them to GitHub Pages automatically.

**For TDS IIT Madras Project - October 2025**

## 23f3000839

---


## ⚡ Quick Start (30 Seconds)

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required environment variables:
- `SECRET`: Your student secret for request validation
- `GITHUB_TOKEN`: GitHub personal access token with repo permissions
- `OPENAI_API_KEY`: OpenAI API key for LLM generation
- `GITHUB_USERNAME`: Your GitHub username

### 3. Run the Application

```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Usage

### Deploy Endpoint

Send a POST request to `/api/deploy` with the following JSON structure:

```json
{
  "email": "student@example.com",
  "secret": "your_secret",
  "task": "captcha-solver-abc123",
  "round": 1,
  "nonce": "ab12-cd34-ef56",
  "brief": "Create a captcha solver that handles ?url=https://.../image.png",
  "checks": [
    "Repo has MIT license",
    "README.md is professional",
    "Page displays captcha URL passed at ?url=...",
    "Page displays solved captcha text within 15 seconds"
  ],
  "evaluation_url": "https://example.com/notify",
  "attachments": [
    {
      "name": "sample.png",
      "url": "data:image/png;base64,iVBORw..."
    }
  ]
}
```

The API will:
1. Validate the secret
2. Return HTTP 200 immediately
3. Process the deployment in the background
4. Generate code using LLM
5. Create GitHub repository
6. Deploy to GitHub Pages
7. Notify the evaluation API

## Architecture

### Components

- **`main.py`**: FastAPI application with `/api/deploy` endpoint
- **`generator.py`**: LLM code generation using OpenAI GPT-4
- **`github_deployer.py`**: GitHub repository creation and Pages deployment
- **`readme_generator.py`**: Professional README.md generation
- **`notifier.py`**: Evaluation API notification with exponential backoff

### Workflow

1. **Request Validation**: Verify secret and required fields
2. **Code Generation**: Use LLM to create HTML/CSS/JS from brief
3. **Repository Creation**: Create GitHub repo with unique name
4. **File Upload**: Push index.html, README.md, LICENSE, and GitHub Actions workflow
5. **Pages Deployment**: Enable GitHub Pages and wait for it to be live
6. **Notification**: POST results to evaluation API with retry logic

## Error Handling

- **Secret Validation**: Returns 401 for invalid secrets
- **Field Validation**: Returns 400 for missing required fields
- **LLM Fallback**: Creates basic HTML if LLM generation fails
- **GitHub Errors**: Handles repository creation and Pages deployment errors
- **Network Retry**: Exponential backoff for evaluation API notifications

## Development

### Testing

Test the API with a sample request:

```bash
curl -X POST http://localhost:8000/api/deploy \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "secret": "your_secret",
    "task": "test-app-123",
    "round": 1,
    "nonce": "test-nonce",
    "brief": "Create a simple calculator app",
    "checks": ["Page loads successfully"],
    "evaluation_url": "https://httpbin.org/post"
  }'
```

### Logs

The application logs all major steps:
- Repository creation
- Code generation
- File uploads
- Pages deployment status
- Evaluation API notifications



### Features Verified
- ✅ API endpoint with secret validation
- ✅ Background task processing
- ✅ LLM code generation (OpenAI GPT-4o)
- ✅ GitHub repo creation and management
- ✅ MIT LICENSE auto-generation
- ✅ Professional README auto-generation
- ✅ GitHub Pages deployment
- ✅ Evaluation notification with retry logic
- ✅ Round 1 (create) and Round 2 (update) support
- ✅ Error handling and fallbacks
