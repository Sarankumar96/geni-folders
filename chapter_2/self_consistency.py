from dotenv import load_dotenv 
from openai import OpenAI  
from google import genai
from collections import Counter
import os

load_dotenv() 
client = OpenAI()  

gemini_api_key = os.getenv("GEMINI_API_KEY")

client_genai = genai.Client(api_key=gemini_api_key)

SYSTEM_PROMPT = """
  Give me one word answer
""" 

user_input=input("USER > ")

messages = [
   {"role":"system","content":SYSTEM_PROMPT}, 
   {"role":"user","content":user_input}
] 
messages_gemini = [
   {"role":"model","content":SYSTEM_PROMPT}, 
   {"role":"user","content":user_input}
] 

answers = [] 

def aiCallGpt():
    response = client.responses.create(
      model="gpt-4.1", 
      input=messages, 
      temperature=2.0
    )  
    return response.output_text 

def aiCallGemini():
    response = client_genai.models.generate_content(
        model="gemini-3.5-flash",
        contents=f"{SYSTEM_PROMPT} User: {user_input} "
      )
    return response.text

def findFrequency():
    counter = Counter(answers)
    print("Final Answer", counter.most_common(1)[0][0])

for i in range(5): 
    resp = aiCallGpt() 
    print(f"No of call ChatGpt {i+1}", resp)
    answers.append(resp)  


for i in range(5):
    resp = aiCallGemini() 
    print(f"No of call Gemini {i+1}", resp)  
    answers.append(resp)     

findFrequency()

