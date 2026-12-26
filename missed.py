#!/usr/bin/env python3
"""Which open questions in local-test did your bot leave without a forecast?
Usage: ./missed.py TOKEN   (run it after your bot; exit code 1 if anything was missed)"""
import json, os, sys, urllib.error, urllib.parse, urllib.request

if len(sys.argv) != 2:
    sys.exit(__doc__)
api = f"http://127.0.0.1:{os.environ.get('PORT', '8765')}/api/posts/?"


def questions(post):
    """(label, question) pairs a post asks to be forecast."""
    if post.get("conditional"):
        for branch in ("question_yes", "question_no"):
            yield f"{post['title']} / {branch}", post["conditional"][branch]
    elif post.get("group_of_questions"):
        for q in post["group_of_questions"]["questions"]:
            yield f"{post['title']} / {q['label']}", q
    elif post.get("question"):
        yield post["title"], post["question"]


total, missed, offset = 0, [], 0
while True:
    query = urllib.parse.urlencode({"tournaments": "local-test", "statuses": "open",
                                    "with_cp": "true", "limit": 50, "offset": offset})
    request = urllib.request.Request(api + query, headers={"Authorization": f"Token {sys.argv[1]}"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            results = json.load(response)["results"]
    except urllib.error.URLError as e:
        sys.exit(f"sandbox API: {e} (is it up, is the token right?)")
    if not results:  # "next" is set even past the last page
        break
    offset += len(results)
    for post in results:
        for label, q in questions(post):
            total += 1
            if not (q.get("my_forecasts") or {}).get("latest"):
                missed.append((q["id"], q["type"], label))

if not total:
    sys.exit("no open questions found: is the sandbox up and the token right?")
for row in missed:
    print("missed: question %s (%s) %s" % row)
print(f"{total - len(missed)} of {total} questions have a forecast")
sys.exit(1 if missed else 0)
