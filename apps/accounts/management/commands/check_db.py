# apps/accounts/management/commands/check_db.py

# 11/04 19:41 (Wed.)
# PURPOSE - run from GitHub Actions CI to catch database failures loudly (debugging)

from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = "Raise an exception if the database connection is unusable."

    def handle(self, *args, **options):
        # 1. Test raw SQL execution
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            row = cursor.fetchone()
        
        # 2. Verify the expected result
        if row != (1,):
            raise RuntimeError("Database smoke test failed: unexpected result returned.")
        
        self.stdout.write(self.style.SUCCESS("Database connection OK"))