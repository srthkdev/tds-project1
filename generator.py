import os
import base64
import json
from typing import List, Dict, Any
from openai import OpenAI
import requests

class LLMCodeGenerator:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
    
    async def generate_app(self, brief: str, checks: List[str], attachments: List[Dict[str, str]]) -> str:
        """
        Generate HTML/JS/CSS code based on the task brief and requirements
        """
        try:
            # Process attachments
            attachment_content = self._process_attachments(attachments)
            
            # Construct prompt for LLM
            prompt = self._construct_prompt(brief, checks, attachment_content)
            
            # Generate code using OpenAI GPT-4
            response = self.client.chat.completions.create(
                model="gpt-4o",
                max_tokens=4000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            
            generated_code = response.choices[0].message.content
            
            # Extract HTML from the response (look for ```html blocks)
            html_code = self._extract_html_code(generated_code)
            
            return html_code
            
        except Exception as e:
            print(f"Error generating code: {str(e)}")
            # Return a basic fallback HTML
            return self._create_fallback_html(brief)
    
    def _process_attachments(self, attachments: List[Dict[str, str]]) -> str:
        """Process data URI attachments and return content description"""
        if not attachments:
            return ""
        
        content_desc = "Attachments provided:\n"
        for attachment in attachments:
            name = attachment.get("name", "unknown")
            url = attachment.get("url", "")
            
            if url.startswith("data:"):
                # Extract data URI content
                try:
                    header, data = url.split(",", 1)
                    mime_type = header.split(":")[1].split(";")[0]
                    content_desc += f"- {name} ({mime_type})\n"
                except:
                    content_desc += f"- {name} (data URI)\n"
            else:
                content_desc += f"- {name} (URL: {url})\n"
        
        return content_desc
    
    def _construct_prompt(self, brief: str, checks: List[str], attachment_content: str) -> str:
        """Construct the prompt for the LLM"""
        checks_text = "\n".join([f"- {check}" for check in checks]) if checks else "No specific checks provided"
        
        prompt = f"""You are an expert web developer. Create a complete, self-contained HTML page that fulfills the following requirements:

TASK BRIEF:
{brief}

VALIDATION CHECKS:
{checks_text}

{attachment_content}

REQUIREMENTS:
1. Create a single HTML file with embedded CSS and JavaScript
2. Use modern web standards (HTML5, CSS3, ES6+)
3. Make it responsive and visually appealing
4. Include Bootstrap 5 from CDN if needed for styling
5. Handle any data from attachments appropriately
6. Ensure all validation checks will pass
7. Make the page functional and user-friendly

Return ONLY the complete HTML code wrapped in ```html``` code blocks. Do not include any explanations or additional text."""

        return prompt
    
    def _extract_html_code(self, response_text: str) -> str:
        """Extract HTML code from LLM response"""
        # Look for ```html blocks
        if "```html" in response_text:
            start = response_text.find("```html") + 7
            end = response_text.find("```", start)
            if end != -1:
                return response_text[start:end].strip()
        
        # Look for ``` blocks (assume HTML if no language specified)
        if "```" in response_text:
            start = response_text.find("```") + 3
            end = response_text.find("```", start)
            if end != -1:
                return response_text[start:end].strip()
        
        # If no code blocks found, return the entire response
        return response_text.strip()
    
    def _create_fallback_html(self, brief: str) -> str:
        """Create a basic fallback HTML if LLM generation fails"""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Generated App</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-5">
        <div class="row justify-content-center">
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header">
                        <h2>Generated Application</h2>
                    </div>
                    <div class="card-body">
                        <p class="lead">Task: {brief}</p>
                        <p>This is a placeholder application. The LLM code generation encountered an error.</p>
                        <div class="alert alert-warning">
                            <strong>Note:</strong> This is a fallback page. Please check the generation logs for errors.
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>"""
