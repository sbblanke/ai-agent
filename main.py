import os
import sys

from call_function import available_functions
from dotenv import load_dotenv
from functions.get_file_content import get_file_content
from functions.get_files_info import get_files_info
from functions.run_python_file import run_python_file
from functions.write_file_content import write_file
from google import genai
from google.genai import types
from prompts import system_prompt


def main():
    load_dotenv()

    verbose = "--verbose" in sys.argv
    args = []
    for arg in sys.argv[1:]:
        if not arg.startswith("--"):
            args.append(arg)

    if not args:
        print("AI Code Assistant")
        print('\nUsage: python main.py "your prompt here" [--verbose]')
        print('Example: python main.py "How do I fix the calculator?"')
        sys.exit(1)

    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    user_prompt = " ".join(args)

    if verbose:
        print(f"User prompt: {user_prompt}\n")

    messages = [
        types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ]

    for _ in range(20):
        try:
            response = generate_content(client, messages, verbose)
            # finished if: no function calls AND response.text is non-empty
            done = (not response.function_calls) and bool(response.text)
            if done:
                print("Final response:")
                print(response.text)
                break

        except Exception as e:
            print(f"Error: {e}")
            break


def generate_content(client, messages, verbose):
    response = client.models.generate_content(
        model="gemini-2.0-flash-001",
        contents=messages,
        config=types.GenerateContentConfig(
            tools=[available_functions], system_instruction=system_prompt
        ),
    )

    if verbose:
        print("Prompt tokens:", response.usage_metadata.prompt_token_count)
        print("Response tokens:", response.usage_metadata.candidates_token_count)

    has_calls = False
    # APPEND: model replies
    for candidate in response.candidates or []:
        messages.append(candidate.content)

        for part in candidate.content.parts or []:
            if part.function_call:
                has_calls = True
                break

    # Handle tool calls, if present
    for function_call_part in response.function_calls or []:
        result = call_function(function_call_part, verbose=verbose)
        tool_part = result.parts[0]
        tool_msg = types.Content(role="user", parts=[tool_part])
        messages.append(tool_msg)

        resp = getattr(tool_part, "function_response", None)
        if not resp or not resp.response:
            print("Function call missing response")
            raise Exception("Function call missing response")

        if verbose:
            print(f"-> {resp.response}")

    return response


def call_function(function_call_part, verbose=False, working_directory="./calculator"):
    name = function_call_part.name
    args = dict(function_call_part.args or {})
    args["working_directory"] = working_directory

    if verbose:
        print(f"Calling function: {name}({args})")
    else:
        print(f" - Calling function: {name}")

    dict_map = {
        "get_files_info": get_files_info,
        "get_file_content": get_file_content,
        "run_python_file": run_python_file,
        "write_file": write_file,
    }

    func = dict_map.get(name)
    if not func:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=name, response={"error": f"Unknown function: {name}"}
                )
            ],
        )

    result = func(**args)
    return types.Content(
        role="tool",
        parts=[
            types.Part.from_function_response(name=name, response={"result": result})
        ],
    )


if __name__ == "__main__":
    main()
