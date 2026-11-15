from tuple_conversions import League


def BuildLeagueDetails(league: League) -> str:
    return f"""{league.name}
  -------------------
  Start Date: {league.start_date.strftime("%m/%d/%Y")}
  End Date: {league.end_date.strftime("%m/%d/%Y")}
  Cuts to Top: {league.top_cut}
  Description: {league.description}"""
