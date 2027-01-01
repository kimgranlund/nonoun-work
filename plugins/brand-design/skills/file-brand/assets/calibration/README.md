# Stamp smoke test

The stamp script's selftest uses the two flat documents in `corpus/` to check packaging.
They are working examples. Their contents do not establish brand readiness.

To run the commands from the filing guide on a separate synthetic sample, start in the
installed plugin's `skills/file-brand/` directory with Bash and Python 3 available.

```sh
python3 -B tests/test_stamp.py
```

The test writes all four forms in a temporary directory and checks them with the bundled
verifier. It neither installs anything nor checks loading in a host.
