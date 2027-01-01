import csv
from collections import defaultdict
from datetime import datetime, timedelta
from itertools import combinations

sessions = defaultdict(list)
with open('sessions.csv', newline='', encoding='utf-8') as source:
    for row in csv.DictReader(source):
        start = datetime.fromisoformat(f"{row['date']} {row['start']}")
        end = datetime.fromisoformat(f"{row['date']} {row['end']}")
        sessions[row['studio']].append((start, end, row['artist']))

line = '{:<9}  {:<15}  {:<15}  {:<11}  {:>7}'
header = line.format('Studio', 'Artist 1', 'Artist 2', 'Overlap', 'Minutes')
print(header)
print('-' * len(header))
counts = {}
for studio, bookings in sorted(sessions.items()):
    counts[studio] = 0
    for first, second in combinations(sorted(bookings), 2):
        start1, end1, artist1 = first
        start2, end2, artist2 = second
        start = max(start1, start2)
        end = min(end1, end2)
        if start < end:
            window = f'{start:%H:%M}-{end:%H:%M}'
            minutes = (end - start) // timedelta(minutes=1)
            print(line.format(studio, artist1, artist2, window, minutes))
            counts[studio] += 1

print('\nConflicts per studio')
for studio, count in counts.items():
    print(f'{studio}: {count}')
