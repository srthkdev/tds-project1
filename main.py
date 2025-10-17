import os
import asyncio
import json
from datetime import datetime
from typing import Dict, Any
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI(title="LLM App Deployment System", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import our modules
from generator import LLMCodeGenerator
from github_deployer import GitHubDeployer
from readme_generator import ReadmeGenerator
from notifier import EvaluationNotifier

# Initialize components
code_generator = LLMCodeGenerator()
github_deployer = GitHubDeployer()
readme_generator = ReadmeGenerator()
notifier = EvaluationNotifier()

@app.get("/")
async def root():
    return {"message": "LLM App Deployment System is running"}

@app.post("/api/deploy")
async def deploy_app(request_data: Dict[str, Any], background_tasks: BackgroundTasks):
    """
    Accepts task requests and triggers background deployment process
    """
    try:
        # Validate secret
        expected_secret = os.getenv("SECRET")
        if not expected_secret:
            raise HTTPException(status_code=500, detail="SECRET not configured")
        
        if request_data.get("secret") != expected_secret:
            raise HTTPException(status_code=401, detail="Invalid secret")
        
        required_fields = ["email", "task", "round", "nonce", "brief", "evaluation_url"]
        for field in required_fields:
            if field not in request_data:
                raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
        
        background_tasks.add_task(process_deployment, request_data)
        
        return {"status": "accepted", "message": "Deployment process started"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

async def process_deployment(request_data: Dict[str, Any]):
    """
    Background task that handles the full deployment process
    """
    try:
        print(f"Starting deployment for task: {request_data['task']}, round: {request_data['round']}")
        
        # Generate app code using LLM
        generated_code = await code_generator.generate_app(
            brief=request_data["brief"],
            checks=request_data.get("checks", []),
            attachments=request_data.get("attachments", [])
        )
        
        # Generate README
        readme_content = await readme_generator.generate_readme(
            brief=request_data["brief"],
            code=generated_code
        )
        
        # Deploy to GitHub (create new repo for round 1, update existing for round 2)
        repo_url, commit_sha, pages_url = await github_deployer.deploy_to_github(
            task_id=request_data["task"],
            code=generated_code,
            readme=readme_content,
            round=request_data["round"]
        )
        
        # Notify evaluation API
        await notifier.notify_evaluation(
            email=request_data["email"],
            task=request_data["task"],
            round=request_data["round"],
            nonce=request_data["nonce"],
            repo_url=repo_url,
            commit_sha=commit_sha,
            pages_url=pages_url,
            evaluation_url=request_data["evaluation_url"]
        )
        
        print(f"Deployment completed successfully for task: {request_data['task']}, round: {request_data['round']}")
        
    except Exception as e:
        print(f"Deployment failed for task {request_data['task']}: {str(e)}")
        # TODO: Implement error notification or retry logic

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
