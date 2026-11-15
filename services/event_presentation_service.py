from tuple_conversions import Event


def BuildEventConfirmationMessage(event: Event, input_name: str) -> str:
    if event.event_type_id == 1:
        event_type_name = "Weekly"
    elif event.event_type_id == 2:
        event_type_name = "Tournament"
    else:
        event_type_name = "League"

    return f"""```
Event Name: {event.event_name}
Event Date: {event.event_date.strftime("%m/%d/%Y")}
Event Type: {event_type_name}
Data Submission Type: {input_name}```
Is this correct?"""
