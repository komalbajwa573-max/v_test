from models.visit import Visit

class TrackerService:
    def __init__(self, database_manager):

        self.database_manager = database_manager

    def track_visit(
        self,
        page_name,
        visitor_ip,
        visit_time
    ):

        visit = Visit(
            page_name,
            visitor_ip,
            visit_time
        )

        self.database_manager.add_visit(
            visit
        )