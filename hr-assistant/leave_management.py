from datetime import date

leave_record = []

def get_logged_in_employee_id() -> str:
    # Placeholder - replace with the ID from the logged-in user's session.
    # The ID must never come from the LLM, because a prompt could make it act as another employee.
    return "E001"

def apply_leave(leave_type: str, start_date: str, end_date: str):
    # fromisoformat raises ValueError for a bad date, which is returned to the LLM as a tool error
    if date.fromisoformat(end_date) < date.fromisoformat(start_date):
        return {"error": "end_date cannot be before start_date"}
    leave = {
        "employee_id": get_logged_in_employee_id(),
        "leave_type": leave_type,
        "start_date": start_date,
        "end_date": end_date
    }
    leave_record.append(leave)
    return {"status": "applied", **leave}

def list_leaves(employee_id: str):
    return [leave for leave in leave_record if leave["employee_id"] == employee_id]

def get_logged_in_employee_details():
    # Placeholder for employee details retrieval logic
    return {
        "employee_id": get_logged_in_employee_id(),
        "name": "John Doe",
        "department": "Engineering",
        "email": "johndoe@example.com",
        "manager": {
            "name": "Jane Smith",
            "email": "yashnigam@gmail.com",
            "employee_id" : "123"   
        }   
    }

def get_leave_balance():
    # Placeholder for leave balance retrieval logic
    return {
        "employee_id": get_logged_in_employee_id(),
        "annual_leave_balance": 10,
        "sick_leave_balance": 5
    }