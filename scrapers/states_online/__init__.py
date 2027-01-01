"""One module per state that publishes inspections online.

Each module defines:
    AGENCY: str            value for inspections.source_agency, such as "VA-VDSS"
    MIN_GAP_S: float       seconds between requests to the state's site
    roster(source) -> list[Home]
        Every licensed home in scope, without visits. Larger homes first where
        the roster gives beds.
    read_home(source, home) -> Home
        The same home with its details, visits and citations.

Import the shapes from ``new_state_records`` and raise ``SourceError`` when a
page does not look the way the parser expects. A home that raises is skipped
and reported. It is never written with a partial record shown as complete.
"""
