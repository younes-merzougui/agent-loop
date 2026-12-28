from pydantic import BaseModel, Field, ValidationError
something = {
    "hr": "Remote work is allowed up to 2 days per week. Annual leave is 20 days.",
    "sales": "Q1 monthly sales were 1200, 1450, and 1600 units.",
    "budget": "Department budgets: Engineering 50000, Marketing 20000, Operations 15000.",
    "stats": "120, 150, 160"
}

search_calls = 0
class StatsInput(BaseModel):
    numbers: list[float]=Field(min_length=1, description="List of numbers to calculate statistics for")
class SearchDocsInput(BaseModel):
    query: str=Field(min_length=1, description="Keyword to search in the documents")
class SaveReportInput(BaseModel):
    content: str = Field(min_length=1, description="The text content to write into the report file.")
    filename: str = Field(min_length=1, description="A simple .txt filename (no slashes or '..'), e.g. 'report.txt'.")

def search_docs(query):
    global search_calls 
    search_calls +=1
    if search_calls==1:
        raise RuntimeError("we have found an error ")
    for key, text in something.items():
        if query.lower() in key.lower() or query.lower()in text.lower():
            return text  
    return "no documents found"  
    

def calculate_stats(numbers):
    total= sum(numbers)
    count= len(numbers)
    return{
        "count":count,
        "sum":total,
        "max":max(numbers),
        "min":min(numbers),
        "average":total/count,

    }
def save_report(filename, content):
    if not filename.endswith(".txt") or "/" in filename or ".." in filename:
        raise ValueError("Invalid filename: must end with '.txt' and cannot contain '/' or '..'.")

    with open(filename , "w") as f:
        f.write(content)
    return f"Saved report to {filename}"
TOOLS = {
    "calculate_stats": {
        "fn": calculate_stats,
        "schema": StatsInput,
        "description": "Calculate count, sum, min, max, and average for a list of numbers.",
    },
    "search_docs": {
        "fn": search_docs,
        "schema": SearchDocsInput,
        "description": "Search local documents for a keyword and return the matching text.",
    },
    "save_report": {
        "fn": save_report,
        "schema": SaveReportInput,
        "description": "Save a text report to a local .txt file.",
    },
}
TOOLS = {
    "calculate_stats": {
        "fn": calculate_stats,
        "schema": StatsInput,
        "description": "Calculate count, sum, min, max, and average for a list of numbers.",
    },
    "search_docs": {
        "fn": search_docs,
        "schema": SearchDocsInput,
        "description": "Search local documents for a keyword and return the matching text.",
    },
    "save_report": {
        "fn": save_report,
        "schema": SaveReportInput,
        "description": "Save a text report to a local .txt file.",
    },
}


if __name__ == "__main__":
    try:
        print(search_docs("stats"))

    except Exception as e:
        print("Caught error:", e)
    print(search_docs("stats"))
    print(save_report("test.txt", "hello world"))
    print(calculate_stats([10, 100, 1234, 550, 680]))