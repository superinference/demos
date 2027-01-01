# Troubleshoot directory size

Run `python3 dir_size.py .` to report the combined size in bytes of regular files in the current directory and its subdirectories. Symbolic links encountered inside the directory are not counted or followed; a symbolic link supplied as the directory is followed. The command runs offline using Python's standard library.

## Quick path

1. Run `python3 dir_size.py .` from the directory containing the script.
2. Check for `Total size: ... bytes`. Run `python3 dir_size.py .; echo $?` to confirm the exit status is `0`.
3. For another directory, replace `.` with its relative path, such as `./data`.

## Symptoms, checks, and fixes

### Path not found

- **Check:** Run `ls -ld ./data` to confirm the path exists and is spelled correctly.
- **Fix:** Supply an existing directory relative to your current working directory.
- **Verify:** Run `python3 dir_size.py .`; expect a byte total and exit status 0. Run `python3 dir_size.py ./missing-directory; test "$?" -eq 1` to check the missing-path error (use a name that does not exist).

### Not a directory

- **Check:** Run `ls -ld ./dir_size.py`; a file cannot be scanned as a directory.
- **Fix:** Supply a directory instead of a file.
- **Verify:** Run `python3 dir_size.py .`; expect a byte total.

### Permission or other filesystem error

- **Check:** Read the error and inspect the affected path with `ls -ld ./data`.
- **Fix:** Use a readable directory or ask its owner to grant access. No partial total is reported after an error.
- **Verify:** Run `python3 dir_size.py ./data` again; expect a byte total and exit status 0.

### Total differs from another tool

- **Check:** This CLI sums logical file sizes recursively, not disk blocks. It counts each regular-file directory entry, skips symbolic links, and may observe changes while files are being modified.
- **Fix:** Compare with a tool configured for logical bytes and the same link and recursion rules; stop writes for a stable snapshot.
- **Verify:** Run `python3 dir_size.py .` twice while files are unchanged; expect the same total.
