import json
from groq import Groq, BadRequestError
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


def run_agent(user_prompt, max_steps=6, trace_file="trace.json"):
    messages = [
        {
            "role": "system",
            "content": "Use the available tools to finish the task. Check tool results before calling the same tool again.",
        },
        {"role": "user", "content": user_prompt},
    ]
    tools = build_groq_tools()
    trace = []

    try:
        for step in range(max_steps):
            try:
                response = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=messages,
                    tools=tools,
                    tool_choice="auto",
                    temperature=0,
                )
            except BadRequestError as e:

                print(f"[Step {step + 1}] API Error: {e}")
                trace.append({"step": step + 1, "type": "error", "content": str(e)})
                messages.append({"role": "user", "content": f"Your tool call was rejected: {e}. Try again."})
                continue

            msg = response.choices[0].message

            if not msg.tool_calls:
                final_answer = msg.content or ""
                trace.append({
                    "step": step + 1,
                    "type": "final_answer",
                    "content": final_answer,
                })
                return final_answer

            thought = getattr(msg, "reasoning", None) or msg.content
            if thought:
                print(f"[Step {step + 1}] Thought: {thought}")
                trace.append({"step": step + 1, "type": "thought", "content": thought})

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
        with open(trace_file, "w", encoding="utf-8") as f:
            json.dump(trace, f, indent=2)


if __name__ == "__main__":
    answer = run_agent(
        "Search the docs for 'sales', calculate stats for the monthly sales numbers you find, and save a short summary to 'sales_report.txt'."
    )
    print("\nFinal Answer:\n" + answer)