import os

from config import CHARACTER_LIMIT
from google.genai import types

schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Returns the content of a specified file.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "working_directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the "
                "working directory. If not provided, lists files in the working "
                "directory itself.",
            ),
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file path to the python script to run",
            ),
        },
        required=["file_path"],
    ),
)


def get_file_content(working_directory, file_path):
    abs_working_dir = os.path.abspath(working_directory)
    abs_file_path = os.path.abspath(os.path.join(working_directory, file_path))
    if not abs_file_path.startswith(abs_working_dir):
        return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
    if not os.path.isfile(abs_file_path):
        return f'Error: File not found or is not a regular file: "{file_path}"'
    try:
        with open(abs_file_path, "r", encoding="utf-8") as f:
            file_content_string = f.read(CHARACTER_LIMIT + 1)
            if len(file_content_string) <= CHARACTER_LIMIT:
                return file_content_string
            else:
                return (
                    file_content_string[:CHARACTER_LIMIT]
                    + f'[...File "{file_path}" truncated at 10000 characters]'
                )
    except Exception as e:
        return f"Error: {e}"
