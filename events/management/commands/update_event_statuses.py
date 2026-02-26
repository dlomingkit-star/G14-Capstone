from django.core.management.base import BaseCommand
from events.models import Event

class Command(BaseCommand):
    help = "Updates the status of all events (Upcoming, Ongoing, Completed) based on current date"

    def handle(self, *args, **kwargs):
        events = Event.objects.all()
        count = 0
        for event in events:
            old_status = event.status
            event.update_status()   # Make sure you defined this method in your Event model
            if event.status != old_status:
                event.save()
                count += 1
        self.stdout.write(self.style.SUCCESS(f"Updated {count} events"))
