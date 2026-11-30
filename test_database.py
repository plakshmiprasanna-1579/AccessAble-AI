
from database.db import create_table, save_scan, get_scan_history

# Create database table
create_table()

# Insert sample scan
save_scan(
    "https://example.com",
    5,
    85.0
)

# Display scan history
history = get_scan_history()

print("DATABASE TEST SUCCESSFUL!")
print("\nSCAN HISTORY:")

for record in history:
    print(record)
