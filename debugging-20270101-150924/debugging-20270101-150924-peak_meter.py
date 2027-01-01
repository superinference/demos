samples = [1200, -9000, 3000]
expected = 9000
actual = max(abs(sample) for sample in samples)

status = "PASS" if actual == expected else "FAIL"
print(f"{status}: expected peak = {expected}, actual peak = {actual}")
raise SystemExit(actual != expected)
