import asyncio
import aiohttp
import json
from typing import Dict, Any

class EvaluationNotifier:
    def __init__(self):
        self.max_retries = 5
        self.base_delay = 1  # Start with 1 second delay
    
    async def notify_evaluation(self, email: str, task: str, round: int, nonce: str, 
                              repo_url: str, commit_sha: str, pages_url: str, 
                              evaluation_url: str):
        """
        Notify the evaluation API with deployment results
        Implements exponential backoff retry logic
        """
        payload = {
            "email": email,
            "task": task,
            "round": round,
            "nonce": nonce,
            "repo_url": repo_url,
            "commit_sha": commit_sha,
            "pages_url": pages_url
        }
        
        for attempt in range(self.max_retries):
            try:
                print(f"Notifying evaluation API (attempt {attempt + 1}/{self.max_retries})")
                print(f"Payload: {json.dumps(payload, indent=2)}")
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        evaluation_url,
                        json=payload,
                        headers={"Content-Type": "application/json"},
                        timeout=aiohttp.ClientTimeout(total=30)
                    ) as response:
                        
                        if response.status == 200:
                            response_text = await response.text()
                            print(f"✅ Successfully notified evaluation API")
                            print(f"Response: {response_text}")
                            return
                        else:
                            print(f"❌ Evaluation API returned status {response.status}")
                            response_text = await response.text()
                            print(f"Response: {response_text}")
                            
            except asyncio.TimeoutError:
                print(f"⏰ Request timeout on attempt {attempt + 1}")
            except aiohttp.ClientError as e:
                print(f"🌐 Network error on attempt {attempt + 1}: {e}")
            except Exception as e:
                print(f"❌ Unexpected error on attempt {attempt + 1}: {e}")
            
            # Calculate delay for next attempt (exponential backoff)
            if attempt < self.max_retries - 1:
                delay = self.base_delay * (2 ** attempt)  # 1, 2, 4, 8, 16 seconds
                print(f"⏳ Waiting {delay} seconds before retry...")
                await asyncio.sleep(delay)
        
        print(f"❌ Failed to notify evaluation API after {self.max_retries} attempts")
        print(f"Final payload that failed: {json.dumps(payload, indent=2)}")
        
        # Log the failure for debugging
        self._log_failure(payload, evaluation_url)
    
    def _log_failure(self, payload: Dict[str, Any], evaluation_url: str):
        """Log failure details for debugging"""
        failure_log = {
            "timestamp": asyncio.get_event_loop().time(),
            "evaluation_url": evaluation_url,
            "payload": payload,
            "max_retries_exceeded": True
        }
        
        print("=" * 50)
        print("EVALUATION NOTIFICATION FAILURE LOG")
        print("=" * 50)
        print(f"URL: {evaluation_url}")
        print(f"Payload: {json.dumps(payload, indent=2)}")
        print("=" * 50)
