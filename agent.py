import  json,os
from groq import Groq
from dotenv import load_dotenv
from pydantic import ValidationError
from tools import TOOLS

load_dotenv("api-code.env")
client=Groq()
def build_groq_tools():
   
    groq_tools = []
    for name ,tool in TOOLS.items():
        groq_tools.append({
            "type":"function",
            "function":{
                "name":name,
                "description":tool["description"],
                "parameters":tool["schema"].model_json_schema(),
            }
        })
    return groq_tools
def execute_tools (name,raw_args):
    if name not in TOOLS:
        return f"Tool {name} not found"
    tool = TOOLS[name]
    try:
        raw_args = json.loads(raw_args) 
        validated = tool["schema"](**raw_args)
        result = tool["fn"](**validated.model_dump())
        return json.dumps(result)
    except json.JSONDecodeError:
        return f"Invalid JSON input: {raw_args}"
    except ValidationError as e:
        return f"Validation error: {e}"
    except Exception as e:
        return f"Tool error: {e}"
def run_agent(user_prompt, max_steps=10):
    messages = list("system","user")
    tools = build_groq_tools()
    for step in range(max_steps):
        response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=messages,
    tools=tools,
    tool_choice="auto",
)
    msg = response.choices[0].message
    if not msg.tool_calls:
        return msg.content
    
print(list(TOOLS.keys()))
print(execute_tools("calculate_stats", '{"numbers": [10, 20, 30]}'))
print(execute_tools("calculate_stats", '{"numbers": []}'))

       