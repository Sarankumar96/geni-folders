from dotenv import load_dotenv 
from openai import OpenAI 

load_dotenv()
client = OpenAI() 

SYSTEM_PROMPT="""
    You are a JavaScript AI Assistant Expert.
    You solve query on JavaScript. 
    If the user question is not related to the JavaScript, then that you can answers only javascript question only.
""" 

while True:
   user_input=input("🙍🏻‍♂️ ")

   if user_input.lower() in ["exit","quit",'bye']:
       break

   response = client.responses.create(
    model="gpt-4.1-mini", 
    input=[
      {"role":"system", "content":SYSTEM_PROMPT},
      {"role":"user", "content":user_input}
    ]
  )

   print("🤖", response.output_text) 

