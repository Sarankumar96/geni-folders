
# from weather_service import get_weather 

# async def get_weather(input:str):  
#   try: 
#       data = get_weather(input) 
#       return {
#             "city": data["location"]["name"],
#             "country": data["location"]["country"],
#             "temperature": data["current"]["temp_c"],
#             "condition": data["current"]["condition"]["text"],
#             "humidity": data["current"]["humidity"],
#             "wind_kph": data["current"]["wind_kph"],
#         }
#   except HTTPException as e: 
#      raise HTTPException(status_code=400, detail=str(e)) 

# def get_weather(place:str):
#      return "34 c" 


# ----------------------------------------------------------------------------------------------------------------------


# """A small command-line assistant that can check weather and convert currency."""

# import asyncio
# import json
# import math
# import re
# from typing import Any

# import requests
# from dotenv import load_dotenv
# from openai import APIError, OpenAI

# from weather_service import get_weather_info


# load_dotenv()
# client = OpenAI()


# def get_weather(tool_input: dict[str, Any]) -> dict[str, Any]:
#     """Return the current weather data for a city."""
#     place = tool_input.get("place")
#     if not isinstance(place, str) or not place.strip():
#         raise ValueError("'place' must be a non-empty city name.")
#     return asyncio.run(get_weather_info(place.strip()))


# def convert(from_currency: str, to_currency: str, amount: float) -> dict[str, Any]:
#     """Get a current exchange rate and calculate the converted amount."""
#     if not all(isinstance(currency, str) and re.fullmatch(r"[A-Za-z]{3}", currency) for currency in (from_currency, to_currency)):
#         raise ValueError("Currency codes must be three-letter ISO codes, such as INR or USD.")
#     if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount < 0:
#         raise ValueError("'amount' must be a non-negative number.")

#     source = from_currency.upper()
#     target = to_currency.upper()
#     if source == target:
#         return {"amount": amount, "from_currency": source, "to_currency": target, "rate": 1.0, "converted_amount": amount}

#     try:
#         response = requests.get(
#             "https://api.frankfurter.dev/v1/latest",
#             params={"base": source, "symbols": target},
#             timeout=10,
#         )
#         response.raise_for_status()
#         data = response.json()
#         rate = data["rates"][target]
#     except (requests.RequestException, ValueError, KeyError, TypeError) as error:
#         raise RuntimeError(f"Could not retrieve an exchange rate for {source} to {target}: {error}") from error

#     return {
#         "amount": amount,
#         "from_currency": source,
#         "to_currency": target,
#         "rate": rate,
#         "converted_amount": round(amount * rate, 2),
#     }


# def conversion_rate(tool_input: dict[str, Any]) -> dict[str, Any]:
#     return convert(tool_input["from_currency"], tool_input["to_currency"], tool_input["amount"])


# AVAILABLE_TOOLS = {
#     "get_weather": get_weather,
#     "conversionRate": conversion_rate,
# }

# # Let the API perform actual tool calling.  This is more reliable than asking the
# # model to imitate Action/Observe JSON in normal text output.
# TOOLS = [
#     {
#         "type": "function",
#         "name": "get_weather",
#         "description": "Get the current weather for a city.",
#         "strict": True,
#         "parameters": {
#             "type": "object",
#             "properties": {"place": {"type": "string", "description": "City name, e.g. Delhi"}},
#             "required": ["place"],
#             "additionalProperties": False,
#         },
#     },
#     {
#         "type": "function",
#         "name": "conversionRate",
#         "description": "Convert an amount between two ISO 4217 currencies using the latest available rate.",
#         "strict": True,
#         "parameters": {
#             "type": "object",
#             "properties": {
#                 "amount": {"type": "number"},
#                 "from_currency": {"type": "string", "description": "Three-letter code, e.g. INR"},
#                 "to_currency": {"type": "string", "description": "Three-letter code, e.g. USD"},
#             },
#             "required": ["amount", "from_currency", "to_currency"],
#             "additionalProperties": False,
#         },
#     },
# ]

# SYSTEM_PROMPT = """
# You are a helpful assistant. Use the available tools when current weather or a
# currency conversion is requested. Give a concise, user-friendly final answer
# after receiving tool output. For requests outside these tools, explain that you
# cannot complete them with the available tools. Never invent weather or exchange
# rate data.
# """.strip()


# def run_tool_call(tool_name: str, arguments: str) -> dict[str, Any]:
#     """Parse and execute one API function call without allowing errors to crash the app."""
#     try:
#         tool_input = json.loads(arguments)
#         if not isinstance(tool_input, dict):
#             raise ValueError("Tool input must be a JSON object.")
#         tool = AVAILABLE_TOOLS.get(tool_name)
#         if tool is None:
#             raise ValueError(f"Unknown tool: {tool_name}")
#         return {"ok": True, "data": tool(tool_input)}
#     except (json.JSONDecodeError, KeyError, TypeError, ValueError, RuntimeError) as error:
#         return {"ok": False, "error": str(error)}
#     except Exception as error:  # Keep unexpected service failures from terminating the conversation.
#         return {"ok": False, "error": f"Unexpected tool error: {error}"}


# def ask_assistant(user_input: str, previous_response_id: str | None) -> tuple[str, str]:
#     """Run tool calls until a final model answer is produced."""
#     request: dict[str, Any] = {
#         "model": "gpt-4o-mini",
#         "instructions": SYSTEM_PROMPT,
#         "input": user_input,
#         "tools": TOOLS,
#     }
#     if previous_response_id:
#         request["previous_response_id"] = previous_response_id

#     response = client.responses.create(**request)
#     for _ in range(4):  # Safety limit in case a model repeatedly calls a tool.
#         tool_calls = [item for item in response.output if item.type == "function_call"]
#         if not tool_calls:
#             return response.output_text or "I could not generate a response.", response.id

#         tool_outputs = []
#         for call in tool_calls:
#             print(f"🪜 Plan: Using {call.name} to answer your request.")
#             print(f"🪜 Action: Tool={call.name}, Input={call.arguments}")
#             result = run_tool_call(call.name, call.arguments)
#             print(f"🪜 Observe: {json.dumps(result, ensure_ascii=False)}")
#             tool_outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(result)})

#         response = client.responses.create(
#             model="gpt-4o-mini",
#             instructions=SYSTEM_PROMPT,
#             previous_response_id=response.id,
#             input=tool_outputs,
#             tools=TOOLS,
#         )

#     return "I stopped because the assistant made too many tool calls for one request.", response.id


# def main() -> None:
#     previous_response_id: str | None = None
#     while True:
#         user_input = input("User > ").strip()
#         if user_input.lower() in {"quit", "stop", "exit"}:
#             break
#         if not user_input:
#             continue

#         print("🪜 Analyse: Understanding your request.")
#         try:
#             answer, previous_response_id = ask_assistant(user_input, previous_response_id)
#             print(f"🤖 Result: {answer}")
#         except APIError as error:
#             print(f"🤖 Result: OpenAI API error: {error}")
#         except Exception as error:
#             print(f"🤖 Result: Request failed: {error}")


# if __name__ == "__main__":
#     main() 
     