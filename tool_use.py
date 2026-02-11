import os
import anthropic

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

calc_tool = {
    "name": "calculate",
    "description": "Vypočíta matematický výraz zadaný ako Python string.",
    "input_schema": {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "Matematický výraz, napr. '2 + 2' alebo '(15 * 3) / 7'"
            }
        },
        "required": ["expression"]
    }
}


def calculate(expression: str) -> str:
    try:
        return str(eval(expression))
    except Exception as e:
        return f"Chyba: {e}"


def chat(user_message: str) -> str:
    print(f"User: {user_message}")

    messages = [{"role": "user", "content": user_message}]

    # prvé volanie - LLM sa rozhodne či použije nástroj
    response = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=1024,
        tools=[calc_tool],
        messages=messages,
    )

    if response.stop_reason == "end_turn":
        text = response.content[0].text
        print(f"Assistant: {text}")
        return text

    # LLM chce použiť nástroj - spracujeme výsledky
    assistant_content = response.content
    messages.append({"role": "assistant", "content": assistant_content})

    tool_results = []
    for block in assistant_content:
        if block.type == "tool_use":
            print(f"  -> volám {block.name}({block.input})")
            result = calculate(block.input["expression"])
            print(f"  <- výsledok: {result}")
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result,
            })

    messages.append({"role": "user", "content": tool_results})

    # druhé volanie - LLM sformuluje odpoveď s výsledkom
    response = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=1024,
        tools=[calc_tool],
        messages=messages,
    )

    text = response.content[0].text
    print(f"Assistant: {text}")
    return text


if __name__ == "__main__":
    chat("Koľko je 1547 * 382 + 99?")
