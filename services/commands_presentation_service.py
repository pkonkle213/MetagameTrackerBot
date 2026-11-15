from output_builder import BuildTableOutput


def BuildCommandsHereOutput(commands: list[tuple[str, str]]) -> list[str]:
    return BuildTableOutput(
        "Commands in this channel", ["Name", "Requirement"], commands
    )


def BuildCommandsUserOutput(commands: list[tuple[str, str | None]]) -> list[str]:
    display_commands = [
        (name, description or "No description") for name, description in commands
    ]
    return BuildTableOutput(
        "Commands available to you",
        ["Name", "Description"],
        display_commands,
    )
