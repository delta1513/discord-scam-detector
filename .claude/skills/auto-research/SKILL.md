---
name: auto-research
description: Automatically improve the Discord scam classifier's prompt files against dataset.csv over N trials, driving false positives to 0 and then maximizing recall. Only trigger when the user explicitly asks for auto-research.
---

# The task

Your task is to trial and implement improvements to this system to reach the specified goal while remaining within the constraints specified below.

# The system

This repository is an evaluation framework for a decision model. You may run eval.py to perform the evaluation and collect results for you to use.

Running that file will re-run all evaluations at cloudflare, and this can take some time. After the file is run, you will get a set of logs which contain all the metrics that you need to understand how the evaluation went.

# The goal

Your primary goal is to get false-positives to 0. Your secondary goal is to maximise recall.

Do not focus on the second goal until the first one is completed.

# The constraints

You should work to achieve the goal without breaking these constraints:
1. You must not introduce any false-positives.
2. You may only alter the question.md file, state_prefix.md file, and then your own results file "results.txt" which must contain the metrics that are relevant to your goal (obtained from the logs).
3. Unless specified by the user, you may only make at most 3 evaluation attempts (which means running eval.py) to try and improve the system

# Running the evaluation

- Run the eval from the repo root (the script opens its files by relative path):

      uv run python eval.py 2>&1 | grep -E "failed to predict|Confusion"

  This prints only the misclassified sample IDs and the final metrics line, which has `false_positives`, `false_negatives`, `recall_score` and `precision_score`. With the current 34-row dataset, a run takes under a minute.
- It needs `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_AUTH_TOKEN` set in the environment.

# After the evaluation

- If the results.txt file is non-existent, run an evaluation and make it.
- You must commit the results.txt and your changes to the md files only if the results are better than any existing metrics. If your changes did not improve the metrics, then you should not commit your changes, and try again until you've exhausted the number of evaluation attempts you have been instructed to perform.
- After you have finished all of your attempts, push your changes directly to main.
