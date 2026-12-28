import json
from groq import Groq
from dotenv import load_dotenv
from pydantic import ValidationError
from tools import TOOLS

load_dotenv("api-code.env")
client = Groq()


def build_groq_tools():
    groq_tools = []
    for name, tool in TOOLS.items():
        groq_tools.append({
            "type": "function",
            "function": {
                "name": name,
                "description": tool["description"],
                "parameters": tool["schema"].model_json_schema(),
            },
        })
    return groq_tools


def execute_tools(name, raw_args):
    if name not in TOOLS:
        return f"Tool {name} not found"
    tool = TOOLS[name]
    try:
        args = json.loads(raw_args)
        validated = tool["schema"](**args)
        result = tool["fn"](**validated.model_dump())
        return json.dumps(result)
    except json.JSONDecodeError:
        return f"Invalid JSON input: {raw_args}"
    except ValidationError as e:
        return f"Validation error: {e}"
    except Exception as e:
        return f"Tool error: {e}"


def run_agent(user_prompt, max_steps=10):
    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant that can call tools to perform tasks. "
                "Read tool outputs carefully and do not repeat a tool call with the same arguments once it succeeds."
            ),
        },
        {"role": "user", "content": user_prompt},
    ]
    tools = build_groq_tools()
    trace = []

    try:
        for step in range(max_steps):
            response = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=0,
            )
            msg = response.choices[0].message

            if not msg.tool_calls:
                final_answer = msg.content or ""
                trace.append({
                    "step": step + 1,
                    "type": "final_answer",
                    "content": final_answer,
                })
                return final_answer

            if msg.content:
                print(f"[Step {step + 1}] Thought: {msg.content}")
                trace.append({
                    "step": step + 1,
                    "type": "thought",
                    "content": msg.content,
                })

            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
            })

            for tool_call in msg.tool_calls:
                name = tool_call.function.name
                arguments = tool_call.function.arguments

                print(f"[Step {step + 1}] Tool Call: {name}({arguments})")
                trace.append({
                    "step": step + 1,
                    "type": "tool_call",
                    "name": name,
                    "arguments": arguments,
                })

                result = execute_tools(name, arguments)

                print(f"[Step {step + 1}] Observation: {result}")
                trace.append({
                    "step": step + 1,
                    "type": "observation",
                    "tool": name,
                    "content": result,
                })

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

        fallback = "Stopped: reached max steps."
        trace.append({
            "step": max_steps,
            "type": "stopped",
            "content": fallback,
        })
        return fallback
    finally:
        with open("trace.json", "w", encoding="utf-8") as f:
            json.dump(trace, f, indent=2)


if __name__ == "__main__":
    answer = run_agent(
        "Search the docs for 'sales', calculate stats for the monthly sales numbers you find, and save a short summary to 'sales_report.txt'."
    )
    print(f"\nFinal Answer:\n{answer}")
