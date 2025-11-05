import os
from groq import Groq

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

def generate_summary(text: str) -> dict:
    """Generate English and Malayalam summaries using Groq API"""
    try:
        client = Groq(api_key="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") #GROQ_API_KEY)
        
        prompt = f"""Summarize the following document for operational understanding. 
Provide:
1. Executive Summary
2. Key Points

Return the response in this exact format:
ENGLISH SUMMARY:
[Your English summary here]

MALAYALAM SUMMARY:
[Your Malayalam summary here]

Document text:
{text[:4000]}  # Limit text to avoid token limits
"""
        
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model="openai/gpt-oss-20b",
            temperature=0.5,
            max_tokens=1500
        )
        
        response = chat_completion.choices[0].message.content
        
        # Parse English and Malayalam summaries
        parts = response.split("MALAYALAM SUMMARY:")
        english_summary = parts[0].replace("ENGLISH SUMMARY:", "").strip()
        malayalam_summary = parts[1].strip() if len(parts) > 1 else "സംഗ്രഹം ലഭ്യമല്ല"
        
        return {
            "summary_en": english_summary,
            "summary_ml": malayalam_summary
        }
    except Exception as e:
        return {
            "summary_en": f"Error generating summary: {str(e)}",
            "summary_ml": "സംഗ്രഹം സൃഷ്ടിക്കുന്നതിൽ പിശക്"
        }