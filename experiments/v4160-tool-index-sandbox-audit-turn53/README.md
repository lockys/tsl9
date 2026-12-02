# Offline proposal sandbox audit

**Disabled:** The previous sandbox observation was exploratory and is **not reliable or approved** following review. The harness resolves Git through PATH; scratch directory creation is not exclusive and cleanup may encounter reparse points; failures can occur after the post-run hashes; and the successful relaxed apply does not establish that strict application succeeds. Do not run the harness. The historical observation below is preserved, not a reproduction instruction.

The former harness copies only the two installed input scripts into a unique temporary directory with their original relative layout and checks the copies' SHA-256 hashes. It uses Git solely to apply the proposal there, then uses PowerShell's `Parser.ParseFile` on both resulting files; it never executes either. It hashes the original scripts, installed Markdown index and proposal before and after, reports differences, and removes the temporary directory. It does not write receipts or change host configuration. Git system/global configuration and parent-repository discovery are disabled for this process. The command uses `--ignore-space-change`: a preliminary attempt without it failed to apply both hunks; the subsequent attempt succeeded. Whitespace-insensitive application is not proof that strict application succeeds.

## Observed result

The reproduction command exited 0. Git apply succeeded with the option above, and the PowerShell parser reported **zero syntax errors** for each patched file. Patched-copy SHA-256 values:

- `skills/scripts/lib/ToolDiscovery.ps1`: `6113ACEAEC843C4BD01997B896DFD8A0A9494516336D8B47A8BEC630F599E33D`
- `skills/scripts/refresh-tool-index.ps1`: `4E3AF77BD601C6A83EB5F7FD2BA4B92D5DC516245547D417FF4AFFFCB59AB53B`

Before and after hashes matched for the two installed inputs, installed `skills/tool-index.md`, and the proposal respectively:

- `90B23FD17680349F6D14053835B6936BBB81E32B103725953E8CEB4654324EDA`
- `2439A5F12A5BFC1D7DAF24E3371BD46773C70518D97359377EF0796379C1D236`
- `5D7A00FDF994DE6E29D8F531674A5CEF59AA84FBE115143CBB26C8D202282C47`
- `06F303F474807174F88A472A11C898EF4689CA7FD02CE61FFF79AA8EE1E02D99`

These checks cover syntax and the listed files' contents at the two measurement times only. They do not establish runtime behavior, safety, tool availability, trust, or executable verification. No patched script, compiler, service, or network operation was run.
