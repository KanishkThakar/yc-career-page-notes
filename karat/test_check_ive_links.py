from check_ive_links import judge
LIVE = {8967856002}
cases = [
    ("post link today: lands on interviewee page", judge("post-link", "https://karat.com/candidates/interview-engineers/", "https://karat.com/candidate-experience/", 200, LIVE), True),
    ("post link fixed: lands on IVE page", judge("post-link", "https://karat.com/candidates/interview-engineers/", "https://karat.com/become-an-interview-engineer/", 200, LIVE), False),
    ("button today: closed job 6611807002", judge("ive-page-button", "https://boards.greenhouse.io/interviewengineering/jobs/6611807002", "https://job-boards.greenhouse.io/interviewengineering?error=true", 200, LIVE), True),
    ("button fixed: live India job", judge("ive-page-button", "https://job-boards.greenhouse.io/interviewengineering/jobs/8967856002", "https://job-boards.greenhouse.io/interviewengineering/jobs/8967856002", 200, LIVE), False),
    ("button fixed: board root", judge("ive-page-button", "https://job-boards.greenhouse.io/interviewengineering", "https://job-boards.greenhouse.io/interviewengineering", 200, LIVE), False),
    ("privacy link 404s", judge("post-link", "https://karat.com/privacynotice/", "https://karat.com/privacynotice/", 404, LIVE), True),
]
p = f = 0
for name, problem, want_problem in cases:
    ok = bool(problem) == want_problem
    p += ok; f += not ok
    print("PASS" if ok else "FAIL", name, "->", problem)
print("pass %d, fail %d" % (p, f))
