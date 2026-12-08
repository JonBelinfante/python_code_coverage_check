# Security policy

## Supported versions

The latest release is supported. A fix is made as a new release.

## Reporting a vulnerability

Please report a vulnerability privately, not as a public issue.

1. Open the **Security** tab of the repository and choose **Report a vulnerability**. That opens a private advisory that only you and the maintainer can read.
2. If that button is not there, open a public issue titled "Security: please contact me" and put **no details** in it. The maintainer will arrange a private way to receive them.

Say which version you used, what you did, what happened and what you expected. A small project that reproduces it is the most useful thing to send. The maintainer reads every report and replies when able, with no promised time. A confirmed problem is fixed in a new release and credited to you if you wish.

## What counts as a security problem

The tool runs your test suite, so it runs your code and your tests. Run it only on code that you trust. A report of any of these is a security problem:

- The tool itself makes a network call.
- The tool writes a file in your project, other than the timings file that you ask for with `--record`. Files that your tests or Python itself write do not count.
- The plugin's wrapper runs a `covtrace.pyz` that does not match its checksum.
- A release file does not match its published checksum.

## Verifying a download

Each release carries `covtrace.pyz.sha256` beside `covtrace.pyz`.

```
shasum -a 256 -c covtrace.pyz.sha256
```

The build is deterministic. Check out the tag and run `python3 tools/build.py --out DIR` to rebuild the file.

## What is not a security problem

A report that is wrong or unclear is not a security problem. Open an ordinary issue (see [CONTRIBUTING.md](CONTRIBUTING.md)).
