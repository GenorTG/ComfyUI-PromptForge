# Plan: External LLM enhancement for the node pack

Session `ses_dab06d9f9ffe0cWNsWkJpk5YEv` · updated 2026-12-09 15:15 · 5/5 done

- [x] Find the user's Krea ref2i workflow on the laptop and inspect seed mode, sampler and refine settings
- [x] Run it twice and compare the actual prompts, seeds and outputs to see what repeats
- [x] Trace the cause in code (seed handling, refine schedule, profile apply, LoRA write)
- [x] Fix it narrowly and verify with two runs that differ
- [x] Sync + restart laptop only, then report

Legend: [x] done · [~] in progress · [ ] pending · [-] cancelled
