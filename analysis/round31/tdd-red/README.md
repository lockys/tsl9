# Clock RED evidence

The initial stub compiled, but the first fixture had an unguarded empty-trace index and did not complete. clock-receipt.json and test_startup_clock-initial.c preserve that invalid attempt; do not treat it as an assertion-based RED run.

The corrected fixture guards the empty trace before indexing the final event. It retains the same native expectations. clock-valid-receipt.json records the valid completed failing run against the unchanged stub. All execution here is authored host test code, never original firmware.
