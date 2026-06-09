from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from openai import OpenAI
from dotenv import load_dotenv
import json
import os
import re

load_dotenv()

app = Flask(__name__)

CORS(app, resources={
    r"/*": {
        "origins": ["http://127.0.0.1:5000", "http://localhost:5000"],
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type"]
    }
})


api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError(
        "Missing OPENAI_API_KEY environment variable. Set it in a .env file at the project root."
    )

client = OpenAI(api_key=api_key)

def validate_input(text):
    if not text or not text.strip():
        return False, "Resume text cannot be empty."
    if len(text.strip()) < 50:
        return False, "Resume text is too short. Please paste a proper resume."
    if len(text) > 5000:
        return False, "Resume text is too long. Please keep it under 5000 characters."
    if re.search(r"<script|javascript:|on\w+\s*=", text, re.IGNORECASE):
        return False, "Invalid input detected."
    return True, ""


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/parse-resume", methods=["POST", "OPTIONS"])
def parse_resume():
    if request.method == "OPTIONS":
        return "", 200

    data = request.json
    resume_text = data.get("resume_text", "")

    # Validate input
    is_valid, error_msg = validate_input(resume_text)
    if not is_valid:
        return jsonify({"error": error_msg}), 400

    prompt = f"""
You are an expert resume parser. Extract all information from the resume below.
Return ONLY a valid JSON object with this EXACT structure (no extra text, no markdown):

{{
    "name": "full name or empty string",
    "email": "email or empty string",
    "phone": "phone number or empty string",
    "location": "city/state or empty string",
    "summary": "professional summary or empty string",
    "skills": ["skill1", "skill2"],
    "experience": [
        {{
            "company": "company name",
            "role": "job title",
            "duration": "e.g. 2 years or Jan 2022 - Dec 2023",
            "years": 0,
            "responsibilities": ["responsibility1", "responsibility2"]
        }}
    ],
    "education": [
        {{
            "degree": "degree name",
            "college": "college/university name",
            "year": 0,
            "grade": "GPA or percentage or empty string"
        }}
    ],
    "certifications": ["cert1", "cert2"],
    "languages": ["language1", "language2"],
    "total_experience_years": 0
}}

Resume:
{resume_text}

IMPORTANT: Return ONLY the JSON object. No explanation. No markdown. No code blocks.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": "You are a professional resume parser. Always return valid JSON only. Never include markdown or extra text."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=1500,
            temperature=0
        )

        raw = response.choices[0].message.content
        result = json.loads(raw)
        return jsonify({"success": True, "data": result})

    except json.JSONDecodeError:
        return jsonify({"error": "Failed to parse resume. Please try again."}), 500
    except Exception as e:
        return jsonify({"error": "Something went wrong. Please try again."}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)