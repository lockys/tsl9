"""Run synthetic and required pinned integration tests in both interpreter modes."""
import pathlib
import subprocess
import sys


def main():
    directory = pathlib.Path(__file__).resolve().parent
    failed = False
    for optimized in (False, True):
        for suite in ('test_adapter', 'integration'):
            command = [sys.executable, '-E', '-B']
            if optimized:
                command.append('-O')
            command += ['-m', 'unittest', suite]
            print('Running ' + ' '.join(['python'] + command[1:]), flush=True)
            try:
                if subprocess.run(command, cwd=directory, check=False).returncode:
                    failed = True
            except OSError as exc:
                print(f'Unable to run {suite}: {exc}', file=sys.stderr)
                failed = True
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
