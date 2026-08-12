from dotenv import load_dotenv 
from openai import OpenAI 

load_dotenv() 

client = OpenAI() 

response = client.embeddings.create(
  input="My name is saran premi", 
  model="text-embedding-3-small"
)

print(len(response.data[0].embedding))