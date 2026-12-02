# Publication digest origin: historical observation only

`results.json` and `replay.json` are retained historical observations from an earlier investigation. They are not evidence of complete Git history or a safe replay. In particular, that investigation did not adequately constrain its working directory, Git environment, lazy fetching, shallow repositories, grafts, historical completeness, or subprocess timeouts and output. A missing historical match must not be interpreted as proof that no such history exists.

`investigate.py` is deliberately disabled and exits with an error immediately, without invoking Git. Do not use these files to justify resealing or claims about complete history.
