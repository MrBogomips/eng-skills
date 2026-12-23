"""Times sixty searches, one after the other, and adds the total to nightly.csv: search.py <version>"""
import csv, sys, time, urllib.request
from datetime import date

start = time.perf_counter()
for _ in range(60):
    urllib.request.urlopen("http://localhost:5080/search?text=mis").read()
elapsed = round((time.perf_counter() - start) * 1000)
with open("perf/nightly.csv", "a", newline="") as file:
    csv.writer(file).writerow([date.today(), sys.argv[1], elapsed])
print(f"search: {elapsed} ms")
