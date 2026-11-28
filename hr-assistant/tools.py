import json
import os

import requests

from leave_management import apply_leave, get_leave_balance, get_logged_in_employee_details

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
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Sends an email to one recipient. Use only when the user explicitly asks to send an email. Never guess the recipient's address; ask the user if it is not given.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {
                        "type": "string",
                        "description": "The recipient's email address."
                    },
                    "subject": {
                        "type": "string",
                        "description": "The subject line of the email."
                    },
                    "html": {
                        "type": "string",
                        "description": "The body of the email as simple HTML."
                    }
                },
                "required": ["to", "subject", "html"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_logged_in_employee_details",
            "description": "Returns the details of the currently logged-in employee.",
            "parameters": {
                "type": "object",
                "properties": {
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_available_leave_balance",
            "description": "Returns the available leave balance for the currently logged-in employee.",
            "parameters": {
                "type": "object",
                "properties": {
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "apply_leave",
            "description": "Applies for leave for the currently logged-in employee and sends an email to manager for approval. Use only when the user explicitly asks to apply for leave. Never guess the leave type or dates; ask the user if they are not given.",
            "parameters": {
                "type": "object",
                "properties": {
                    "leave_type": {
                        "type": "string",
                        "description": "The type of leave being applied for (e.g., 'annual', 'sick', etc.)."
                    },
                    "start_date": {
                        "type": "string",
                        "description": "The start date of the leave in YYYY-MM-DD format."
                    },
                    "end_date": {
                        "type": "string",
                        "description": "The end date of the leave in YYYY-MM-DD format."
                    }
                },
                "required": ["leave_type", "start_date", "end_date"]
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

def send_email(to: str, subject: str, html: str):
    # onboarding@resend.dev is Resend's test sender; it only delivers to your own Resend account email
    response = requests.post(
        "https://api.resend.com/emails",
        # read the key at call time, so that load_dotenv() has already run
        headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}"},
        # json= also sets the Content-Type: application/json header
        json={"from": "onboarding@resend.dev", "to": to, "subject": subject, "html": html},
        timeout=30,
    )
    if not response.ok:
        # return Resend's error message, so that the LLM can tell the user why it failed
        return {"error": f"Resend error {response.status_code}: {response.text[:200]}"}
    return {"status": "sent", "email_id": response.json()["id"]}

# registry: tool name -> python function. Argument names must match the "properties" in TOOLS.
TOOL_FUNCTIONS = {
    "get_current_datetime": get_current_datetime,
    "greet_user": lambda name="User": f"Hello, {name}, you are being greeted by a Tool Call!",
    "get_weather_for_latitude_longitude": get_weather_for_latitude_longitude,
    "get_latitude_longitude_for_city": get_latitude_longitude_for_city,
    "send_email": send_email,
    "get_current_logged_in_employee_details": get_logged_in_employee_details,
    "get_available_leave_balance": get_leave_balance,
    "apply_leave": apply_leave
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
