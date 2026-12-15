import importlib.util, sys
spec = importlib.util.spec_from_file_location("c", sys.argv[1] if len(sys.argv) > 1 else "check_attestations.py")
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
cases = [
    ("as of October 22, 2026 and October 30, 2026 at 5:00 PM", ("2026", "Oct")),
    ("as of 16 January 2026 and 30 January 2026 at 5:00 PM", ("2026", "Jan")),
    ("as of 14\nMarch 2025 and 31 March 2025 at 5:00 pm SGT", ("2025", "Mar")),
    ("Notes to the Redemption Assets Report\nDecember 2024\nlicence granted on 1 July 2024 ... December 2024", ("2024", "Dec")),
    ("PYUSD Redemption Assets Report as of October 15, 2025 at 6:00 PM", ("2025", "Oct")),
    ("", None),
]
ok = fail = 0
for text, want in cases:
    got = c.report_month(text)
    if got == want: ok += 1
    else: fail += 1; print("FAIL", repr(text[:40]), got, want)
print(f"pass {ok}, fail {fail}")
sys.exit(1 if fail else 0)
