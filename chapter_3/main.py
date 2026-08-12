from dotenv import load_dotenv
from openai import OpenAI
import json
import requests
import asyncio 
import subprocess
from pathlib import Path
from weather_service import get_weather_info

load_dotenv()
client = OpenAI()

COMMAND_WORKING_DIRECTORY = Path(__file__).resolve().parent


def systemCommand(cmd: str):
    """Run a Windows shell command in this chapter's directory.

    The structured result gives the model enough information to report a
    command failure instead of assuming that a tool call succeeded.
    """
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=COMMAND_WORKING_DIRECTORY,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        return "Command failed: it exceeded the 30-second limit."
    except OSError as error:
        return f"Command failed to start: {error}"

    output = (result.stdout or result.stderr).strip()
    if result.returncode == 0:
        return f"Command succeeded (exit code 0). Output: {output or '(no output)'}"
    return f"Command failed (exit code {result.returncode}). Output: {output or '(no output)'}"


def getWeather(place: str):
     return asyncio.run(get_weather_info(place.strip()))

def conversionRate(payload):
    from_currency = payload['from_currency'].upper()
    to_currency = payload['to_currency'].upper()
    amount = float(payload['amount'])
    url = f"https://api.frankfurter.dev/v1/latest?base={from_currency}&symbols={to_currency}"

    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        rate = resp.json()["rates"][to_currency]
        converted_amount = round(amount * rate, 2)
        return f"{amount:g} {from_currency} = {converted_amount:g} {to_currency}"
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        return f"Currency conversion failed: {error}"


AVAIABLE_TOOLS_MAP = {
    'getWeather': getWeather,
    'conversionRate': conversionRate,
    'systemCommand': systemCommand
}

SYSTEM_PROMPT = """
    You are a helpful AI expert who solves user queries step by step using strict reasoning and structured thinking.

    You must follow these fixed stages in every conversation:
    Analyse → Plan → Action → Observe → Result methodology for every task.

    Description of Each Step:
    1. Analyse - Analyze and interpret the user's query.
    2. Plan - Decide which available tool(s) should be used.
    3. Action - Call only one tool with relevant input.
    4. Observe - Wait for the output (observation) from the tool call.
    5. Result - Generate a final answer for the user based on observations.

    Rules
   - Never skip any step — You must go through each stage one by one in order.
   - Only one function call per `Action` step.
   - Never call a function before reaching the `Action` step.
   - You can only proceed to `analyze` after an actual output is observed.
   - You must handle unknown or unclear queries by stating you're unable to solve them with the available tools.
   - Do not answer the final user query until the `Result` step.
   - You must follow the output json format.
   - Return exactly ONE JSON object per response. Do not return multiple JSON objects, a JSON array, or Markdown code fences.

   Output JSON format:
   {
       "step": "string",
       "content": "string",
       "tool": "The name of the tool if step is Action",
       "input": "The input parameter for the tool",
       "output": "The final result if step is Result"
   }

   Available Tools:
   - "getWeather": Accepts the place name as input and return the current weather of that location
   - "conversionRate": Accept {amount, from_currency, to_currency} as an input and returns the conversion result as output
   - "systemCommand": Accepts a Windows Command Prompt command and runs it in the chapter_3 directory.
     Check the Observe step before reporting success. A failed command must be reported as failed in Result.
     For example, create login files with: mkdir output && type nul > output\\login.html && type nul > output\\login.css
     Never use `echo 'HTML with <tags>' > file` in Command Prompt: single quotes do not quote special characters there.
     To create a file containing HTML or CSS, invoke PowerShell and pass the content to `Set-Content`, for example:
     powershell -NoProfile -Command "New-Item -ItemType Directory -Force -Path 'output' | Out-Null; Set-Content -Path 'output/login.html' -Encoding utf8 -Value '<!DOCTYPE html><html><body><h1>Login</h1></body></html>'"

   Example:
   User: What is the weather of Delhi?
   Output: {"step": "Analyse", "content": "The user is interesetd in weather data of Delhi" }
   Output: {"step": "Plan", "content": "From the available tools I need to call the getWeather" }
   Output: {"step": "Action", "tool": "getWeather", "input": "Delhi" }
   Output: {"step": "Observe", "content": "32 degree celecious" }
   Output: {"step": "Result", "output": "Delhi weather is 32 C" }

"""

def parse_step_response(content):
    """Read the first JSON object when a model accidentally returns multiple steps."""
    content = (content or "").strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1] if "\n" in content else ""
        content = content.rsplit("```", 1)[0].strip()

    json_start = content.find("{")
    if json_start == -1:
        raise ValueError("The model response did not contain a JSON object.")

    resp, _ = json.JSONDecoder().raw_decode(content[json_start:])
    if isinstance(resp, str):
        resp = json.loads(resp)
    if not isinstance(resp, dict) or "step" not in resp:
        raise ValueError("The model response is not a valid step object.")
    return resp

messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    
]
while True:
    user_input = input("User > ")
    messages.append({"role": "user", "content": user_input}) 

    if user_input.lower() in ["quit","exit","end"]:
        break 

    while True:
        response = client.responses.create(
            model="gpt-4o-mini",
            input=messages
        )

        response_content = response.output_text
        try:
            resp = parse_step_response(response_content)
        except (json.JSONDecodeError, ValueError) as error:
            print(f"🤖 Invalid model response: {error}. Retrying...")
            messages.append({"role": "assistant", "content": response_content})
            messages.append({"role": "user", "content": "Return only one valid JSON step object."})
            continue

        if resp['step'] == 'Action':
            tool_name = resp['tool']
            tool_input = resp['input']
            print(f"🪓 Tool = {tool_name} and Input = {tool_input}")

            if tool_name in AVAIABLE_TOOLS_MAP:
                tool_resp = AVAIABLE_TOOLS_MAP[tool_name](tool_input)
                messages.append({"role": "assistant", "content": json.dumps({"step": "Observe", "content": tool_resp })})
                print(f"🪜 Observe: {tool_resp} ")
                continue

        if resp['step'] == 'Result':
            print(f"🤖 {resp['step']}: {resp['output']} ")
            break

        print(f"🪜 {resp['step']}: {resp['content']} ")
        messages.append({"role": "assistant", "content": json.dumps(resp)})
