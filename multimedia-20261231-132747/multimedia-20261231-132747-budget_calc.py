bars = [("Mon", 42), ("Tue", 67), ("Wed", 55), ("Thu", 89), ("Fri", 73)]
total_units = sum(v for _, v in bars)
unit = 250
total = total_units * unit
cap = 2000
diff = total - cap
print("chart.bmp: 'Requests per day' bar chart - Mon 42, Tue 67, Wed 55, Thu 89, Fri 73 (units)")
print("landscape.webp: stylized landscape of blue-grey mountains, a yellow sun, and a lake under a blue sky")
print(f"Total units: {total_units}  ->  {total_units} x ${unit} = ${total:,}")
if diff > 0:
    verdict = f"EXCEEDS the ${cap:,} cap by ${diff:,}"
elif diff < 0:
    verdict = f"FALLS SHORT of the ${cap:,} cap by ${-diff:,}"
else:
    verdict = f"EXACTLY at the ${cap:,} cap"
print(f"Verdict: {verdict}")
