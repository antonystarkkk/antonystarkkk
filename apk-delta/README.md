# APK Delta

Find out why an Android build grew. Compare two local APK files with Python 3.9+ and its standard library. No SDK, extraction or network access required.

From this folder, run

```sh
python3 apk_delta.py previous.apk current.apk
python3 apk_delta.py previous.apk current.apk --json --max-growth 102400 > report.json
```

The second command allows up to 100 KiB of growth. Exit code 0 means success, 1 means the build exceeded the budget and 2 means an input or argument error.

### Reading the report

This example uses the tiny synthetic archives from the tests.

```text
APK 122 → 132 bytes (+10)
Archive overhead +0 bytes
         +10  resized  'classes.dex'
```

Entries appear in descending order of absolute compressed size change. Positive numbers mean growth. Archive overhead includes headers, alignment padding and signing blocks. Add this figure to the entry changes to recover the total file size change.

Compare the same build variant and CPU architecture. The tool reads ZIP metadata and measures APK bytes on disk. It cannot predict Play Store delivery size or installed size. It skips equal-size changes, rejects duplicate file names and does not validate signatures or file contents.

### Contributing

Run `python3 -B -m unittest -v` in this folder. Include a small synthetic ZIP test with fixes. For bug reports, share your Python version, command and expected output. Keep proprietary APKs and private paths out of public issues.

[MIT license](../LICENSE)
