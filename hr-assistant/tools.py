import json

# A tool to return current date and time in ISO format, for use in LLM prompts. This is a simple example of a tool that can be used to provide additional context to the LLM.
# below is a tool definition in json format, which will be passed to the OpenAI API in the tools parameter of the chat.completions.create() call. The LLM can then call this tool by name, and the API will return the tool's output to the LLM.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_current_datetime",
            "description": "Returns the current date and time in a human-readable format.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "greet_user",
            "description": "Greets the user by name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "The name of the user to greet."
                    }
                },
                "required": ["name"]
            }
        }
    },{
        "type": "function",
        "function": {
            "name": "get_weather_for_latitude_longitude",
            "description": "Provides weather information for a given latitude and longitude.",
            "parameters": {
                "type": "object",
                "properties": {
                    "latitude": {
                        "type": "number",
                        "description": "The latitude of the location."
                    },
                    "longitude": {
                        "type": "number",
                        "description": "The longitude of the location."
                    }
                },
                "required": ["latitude", "longitude"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_latitude_longitude_for_city",
            "description": "Returns the latitude and longitude for a given city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "The city for which to get latitude and longitude."
                    }
                },
                "required": ["city"]
            }
        }
    }
]

def get_current_datetime():
    from datetime import datetime
    # human-readable, e.g. "Saturday, 21 November 2026, 10:52 AM"
    now = datetime.now()
    return f"Today's date and time: {now.strftime('%A, %d %B %Y, %I:%M %p')}"

def get_weather_for_latitude_longitude(latitude: float, longitude: float):
    # Placeholder implementation - replace with actual weather API call
    return f"Weather information for latitude {latitude}, longitude {longitude} is Sunny and temrature is 30 degree celsius"  # Example response

def get_latitude_longitude_for_city(city: str):
    # Placeholder implementation - replace with actual geocoding API call
    return {"latitude": 40.7128, "longitude": -74.0060}  # Example: New York City coordinates

# registry: tool name -> python function. Argument names must match the "properties" in TOOLS.
TOOL_FUNCTIONS = {
    "get_current_datetime": get_current_datetime,
    "greet_user": lambda name="User": f"Hello, {name}, you are being greeted by a Tool Call!",
    "get_weather_for_latitude_longitude": get_weather_for_latitude_longitude,
    "get_latitude_longitude_for_city": get_latitude_longitude_for_city,
}


def execute_tool(tool_call) -> str:
    """Runs one tool call requested by the LLM and returns the result as a string.
    Errors are returned as text (not raised) so the LLM can see them and recover."""
    name = tool_call.function.name
    try:
        # arguments arrive as a JSON string, e.g. '{"city": "Pune"}'
        args = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError:
        args = {}
    print(f"Executing tool: {name} id: {tool_call.id} args: {args}")

    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return json.dumps({"error": f"Unknown tool: {name}"})
    try:
        result = func(**args)
    except Exception as e:
        return json.dumps({"error": f"Tool {name} failed: {type(e).__name__}: {e}"})
    # tool messages must have string content
    return result if isinstance(result, str) else json.dumps(result)
