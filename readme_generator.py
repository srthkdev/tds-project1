import os
from openai import OpenAI

class ReadmeGenerator:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
    
    async def generate_readme(self, brief: str, code: str) -> str:
        """
        Generate a professional README.md using LLM
        """
        try:
            # Extract key information from the code
            code_summary = self._analyze_code(code)
            
            # Construct prompt for README generation
            prompt = self._construct_readme_prompt(brief, code_summary)
            
            # Generate README using OpenAI GPT-4
            response = self.client.chat.completions.create(
                model="gpt-4o",
                max_tokens=2000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            
            readme_content = response.choices[0].message.content
            
            # Add MIT License section
            readme_content += self._add_license_section()
            
            return readme_content
            
        except Exception as e:
            print(f"Error generating README: {str(e)}")
            # Return a basic fallback README
            return self._create_fallback_readme(brief)
    
    def _analyze_code(self, code: str) -> str:
        """Analyze the generated code to extract key features"""
        features = []
        
        # Check for common libraries/frameworks
        if "bootstrap" in code.lower():
            features.append("Bootstrap 5 for responsive design")
        
        if "fetch(" in code or "XMLHttpRequest" in code:
            features.append("API integration")
        
        if "localStorage" in code:
            features.append("Local storage for data persistence")
        
        if "addEventListener" in code or "onclick" in code:
            features.append("Interactive JavaScript functionality")
        
        if "canvas" in code.lower():
            features.append("Canvas-based graphics")
        
        if "form" in code.lower():
            features.append("Form handling")
        
        if "table" in code.lower():
            features.append("Data table display")
        
        if "chart" in code.lower() or "graph" in code.lower():
            features.append("Data visualization")
        
        return ", ".join(features) if features else "Basic HTML/CSS/JavaScript functionality"
    
    def _construct_readme_prompt(self, brief: str, code_features: str) -> str:
        """Construct the prompt for README generation"""
        prompt = f"""Create a professional README.md for a web application with the following requirements:

APPLICATION BRIEF:
{brief}

TECHNICAL FEATURES DETECTED:
{code_features}

Please create a comprehensive README.md that includes:

1. **Project Title** - A clear, descriptive title
2. **Description** - Brief overview of what the application does
3. **Features** - List of key functionality
4. **Live Demo** - Section mentioning the GitHub Pages URL
5. **Setup Instructions** - How to run locally (if applicable)
6. **Usage** - How to use the application
7. **Technical Details** - Brief explanation of the implementation
8. **Technologies Used** - List of frameworks/libraries used

Make it professional, well-formatted with proper markdown, and suitable for a GitHub repository. Keep it concise but informative.

Return ONLY the README.md content without any additional text or explanations."""

        return prompt
    
    def _add_license_section(self) -> str:
        """Add MIT License section to README"""
        return """

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

This is a generated application. For questions or issues, please contact the repository owner.
"""
    
    def _create_fallback_readme(self, brief: str) -> str:
        """Create a basic fallback README if LLM generation fails"""
        return f"""# Generated Web Application

## Description

{brief}

This is a web application generated using an LLM-based deployment system.

## Features

- Responsive design
- Modern web standards
- Interactive functionality

## Live Demo

This application is deployed on GitHub Pages. The live URL will be available after deployment.

## Setup

To run this application locally:

1. Clone this repository
2. Open `index.html` in your web browser
3. Or serve it using a local web server

## Usage

Simply open the application in your web browser to use it.

## Technologies Used

- HTML5
- CSS3
- JavaScript (ES6+)
- Bootstrap 5 (if applicable)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

This is a generated application. For questions or issues, please contact the repository owner.
"""
