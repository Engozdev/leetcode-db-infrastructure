import os
import seeders.seed_V1
import seeders.seed_V2
import seeders.seed_V3
import seeders
from pathlib import Path

current_script_dir = Path(__file__).parent
SEED_COUNT = int(os.getenv("SEED_COUNT", 10))
MIGRATION_VERSION = os.getenv("MIGRATION_VERSION")

if MIGRATION_VERSION == None or MIGRATION_VERSION == "latest":
    MIGRATION_VERSION = 10000000

MIGRATION_VERSION = int(MIGRATION_VERSION)

seeder_versions = [
    (1, seeders.seed_V1.run),
    (2, seeders.seed_V2.run),
    (3, seeders.seed_V3.run),
]

for version, seeder in seeder_versions:
    if version > MIGRATION_VERSION:
        break
    seeder()
