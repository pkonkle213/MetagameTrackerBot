from tuple_conversions import Event, Store


def BuildStoreEventSubmissionMessage(event: Event) -> str:
    return (
        f"New data for {event.event_date.strftime('%B %-d')}'s "
        f"{event.event_name} event has been submitted! Use the "
        "`/submit archetype` command to input an archetype!"
    )


def BuildHubEventSubmissionMessage(store: Store, event: Event) -> str:
    event_date = event.event_date.strftime("%B %d")
    return (
        f"New event submitted for {store.store_name}: "
        f"{event.event_name} ({event_date}). Waiting for archetypes..."
    )
