# APP native TU compiler-resource dependency audit

`src/native/clock/clock_original.c` is a real APP native unit listed in `src/source-build-manifest.json` as `clock-original`. With the manifest's `queue-consumer-a0-a5` C and C++ profiles, NDK 27.1.12297006 Windows clang 18 compiled it offline with `-MD`; both depfiles include the actual compiler resource `lib/clang/18/include/stdint.h` and the TU itself. No NDK sysroot header was observed; the sysroot is not injected. This is not a claim about other units or the linked APP image.

Reproduce on this machine (the receipt contains absolute paths):

```powershell
$bin = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python scripts/audit-app-native-resource.py --tool-dir $bin --compare analysis/app-native-resource-local.json
python -m unittest discover -s tests -p test_app_native_resource.py -v
```

The local receipt pins compiler executable bytes/version, manifest and every observed dependency's content hash, paths, flags and resource/sysroot locations. Replay checks existing input hashes before running clang, then regenerates both depfiles and compares the complete result. Tests mutate and delete temporary copies representing a pinned compiler and header; they do not modify the installed NDK or candidate. Re-measurement detects additional/removed dependencies as well as changed bytes. Compiler executable pinning does not authenticate the toolchain installation, dynamically loaded libraries, environment, or unobserved inputs; hashes are not a signed trust root. This is an offline preprocessing/compilation dependency audit, not hardware or firmware validation.
