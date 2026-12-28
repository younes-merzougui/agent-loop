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
print(json.dumps(build_groq_tools(), indent=2))
       #testing my github actions   