# AI collaboration
1. Owner approves an issue with acceptance criteria.
2. Codex implements on a feature branch.
3. Claude Free reviews frontend source manually; attach actual patch or review to PR.
4. Run `python scripts/deepseek_review.py` locally on a committed feature branch after fetching origin/main.
5. Run CI and attach the actual review output. Treat AI findings as untrusted suggestions.
6. Owner reviews and merges. No automatic production deployment.
Never send secrets, patient data or sensitive diffs to external models. Local review is opt-in.
No AI contribution is credited until its actual output is used or recorded.
